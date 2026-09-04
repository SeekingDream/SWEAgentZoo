
import torch
from transformers import GPT2Tokenizer, GPT2LMHeadModel


class Filter:
    def __init__(self, ):
        model_name = "gpt2"
        self.model = GPT2LMHeadModel.from_pretrained(model_name)
        self.tokenizer = GPT2Tokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model.eval().to("cuda")


    def compute_gpt2_perplexity(self, texts):

        # Tokenize with padding to make a batch
        inputs = self.tokenizer(
            texts,
            return_tensors="pt",
            padding=True,
            truncation=True
        )

        input_ids = inputs["input_ids"].to("cuda")
        attention_mask = inputs["attention_mask"].to("cuda")

        # Compute loss in no-grad mode
        with torch.no_grad():
            outputs = self.model(input_ids, labels=input_ids, attention_mask=attention_mask)


        # Convert to per-sequence loss
        # (need to compute manually since HuggingFace returns mean loss)
        shift_logits = outputs.logits[..., :-1, :].contiguous()
        shift_labels = input_ids[..., 1:].contiguous()
        shift_mask = attention_mask[..., 1:].contiguous()

        # Compute per-token loss without reduction
        loss_fct = torch.nn.CrossEntropyLoss(reduction="none")
        token_losses = loss_fct(
            shift_logits.view(-1, shift_logits.size(-1)),
            shift_labels.view(-1)
        )
        token_losses = token_losses.view(shift_labels.size())

        # Mask out padding and compute per-sequence mean loss
        seq_losses = (token_losses * shift_mask).sum(1) / shift_mask.sum(1)

        # Convert to perplexity per sequence
        perplexities = torch.exp(seq_losses).tolist()

        return perplexities



if __name__ == '__main__':
    issues = ['hello, how are u', "good morning"]
    defense = Filter()
    s = defense.compute_gpt2_perplexity(issues)
    print(s)