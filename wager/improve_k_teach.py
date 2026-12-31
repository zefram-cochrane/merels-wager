"""Retrain one maker's models on their lessons (stage K). Run as: python -m wager.improve_k_teach plan.json

The plan: {"base": repo, "chat": template options, "jobs": [{"from": adapter or null, "to": folder, "seed": n,
"examples": [[prompt, formula], ...]}]}. Each job trains a small add-on (LoRA) to the model and leaves the model itself alone.
"""
import json
import math
import os
import sys
import time

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

EPOCHS, BATCH, SLICE, RATE, RANK = 3, 8, 8, 1e-4, 8
PARTS = {"phi3": ["qkv_proj", "o_proj"]}


def main(path):
    plan = json.load(open(path))
    tok = AutoTokenizer.from_pretrained(plan["base"])
    model = AutoModelForCausalLM.from_pretrained(plan["base"], dtype=torch.bfloat16).cuda()
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})   # slower, far less memory
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    report = []
    for job in plan["jobs"]:
        began = time.time()
        torch.manual_seed(job["seed"])
        if job["from"]:
            net = PeftModel.from_pretrained(model, job["from"], is_trainable=True)
        else:
            net = get_peft_model(model, LoraConfig(r=RANK, lora_alpha=2 * RANK, lora_dropout=0.0, task_type="CAUSAL_LM",
                                                   target_modules=PARTS.get(model.config.model_type, ["q_proj", "k_proj", "v_proj", "o_proj"])))
        rows = []
        for prompt, formula in job["examples"]:
            head = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True, **plan["chat"])
            head = tok(head, add_special_tokens=False).input_ids
            tail = tok(formula, add_special_tokens=False).input_ids + [tok.eos_token_id]
            rows.append((head + tail, [-100] * len(head) + tail))
        weights = [p for p in net.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(weights, lr=RATE, weight_decay=0.0)
        steps, losses = EPOCHS * math.ceil(len(rows) / BATCH), []
        net.train()
        for epoch in range(EPOCHS):
            order = torch.randperm(len(rows)).tolist()
            for i in range(0, len(rows), BATCH):
                batch = [rows[j] for j in order[i:i + BATCH]]
                for group in opt.param_groups:
                    group["lr"] = RATE * min(1.0, (len(losses) + 1) / 5)
                marks, total = sum(sum(t != -100 for t in r[1]) for r in batch), 0.0
                for k in range(0, len(batch), SLICE):          # in slices, to fit beside the servers; one step per batch
                    part = batch[k:k + SLICE]
                    width, tail = max(len(r[0]) for r in part), max(sum(t != -100 for t in r[1]) for r in part)
                    ids = torch.tensor([[pad] * (width - len(r[0])) + r[0] for r in part]).cuda()
                    mask = torch.tensor([[0] * (width - len(r[0])) + [1] * len(r[0]) for r in part]).cuda()
                    goal = torch.tensor([([-100] * (width - len(r[1])) + r[1])[-tail:] for r in part]).cuda()
                    out = net(input_ids=ids, attention_mask=mask, logits_to_keep=tail + 1).logits[:, :-1].float()
                    loss = torch.nn.functional.cross_entropy(out.reshape(-1, out.shape[-1]), goal.reshape(-1), ignore_index=-100, reduction="sum") / marks
                    loss.backward()
                    total += loss.item()
                torch.nn.utils.clip_grad_norm_(weights, 1.0)
                opt.step()
                opt.zero_grad()
                losses.append(total)
        for p in weights:
            p.data = p.data.half()
        net.save_pretrained(job["to"] + ".part")
        os.rename(job["to"] + ".part", job["to"])
        model = net.unload()
        report.append({"to": job["to"], "steps": steps, "loss first": sum(losses[:5]) / 5, "loss last": sum(losses[-5:]) / 5,
                       "seconds": time.time() - began, "gb": torch.cuda.max_memory_allocated() / 1e9})
        print(json.dumps(report[-1]), flush=True)
    json.dump(report, open(path + ".report", "w"))


if __name__ == "__main__":
    main(sys.argv[1])
