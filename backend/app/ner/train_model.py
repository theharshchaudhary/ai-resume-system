import spacy
from spacy.training import Example
from spacy.util import minibatch, compounding
import random
import os

def train_ner_model(output_dir: str = "app/ner/model", n_iter: int = 200):
    print("[spaCy NER] Loading large base model...")
    
    # Use large model for better accuracy
    try:
        nlp = spacy.load("en_core_web_lg")
        print("[spaCy NER] Using en_core_web_lg")
    except:
        nlp = spacy.load("en_core_web_sm")
        print("[spaCy NER] Fallback to en_core_web_sm")

    # Get NER pipe
    if "ner" not in nlp.pipe_names:
        ner = nlp.add_pipe("ner")
    else:
        ner = nlp.get_pipe("ner")

    # Add custom labels
    labels = ["SKILL", "JOB_TITLE", "INSTITUTION", "DEGREE", "TOOL", "LANGUAGE"]
    for label in labels:
        ner.add_label(label)

    # Load combined training data
    from app.ner.prepare_data import get_combined_training_data
    TRAIN_DATA = get_combined_training_data()

    # Convert to spaCy examples
    examples = []
    skipped = 0
    for text, annotations in TRAIN_DATA:
        try:
            doc = nlp.make_doc(text)
            example = Example.from_dict(doc, annotations)
            examples.append(example)
        except Exception as e:
            skipped += 1

    print(f"[spaCy NER] Training on {len(examples)} examples ({skipped} skipped)")
    print(f"[spaCy NER] Running {n_iter} iterations...")

    other_pipes = [pipe for pipe in nlp.pipe_names if pipe != "ner"]

    with nlp.disable_pipes(*other_pipes):
        optimizer = nlp.resume_training()
        
        # Learning rate warmup
        optimizer.learn_rate = 0.0005

        best_loss = float("inf")
        no_improve = 0

        for iteration in range(n_iter):
            random.shuffle(examples)
            losses = {}

            batches = minibatch(examples, size=compounding(16.0, 128.0, 1.001))
            for batch in batches:
                nlp.update(batch, sgd=optimizer, drop=0.2, losses=losses)

            current_loss = losses.get("ner", 0)

            if (iteration + 1) % 10 == 0:
                print(f"[spaCy NER] Iteration {iteration + 1}/{n_iter} — Loss: {current_loss:.4f}")

            # Save best model
            if current_loss < best_loss:
                best_loss = current_loss
                no_improve = 0
                os.makedirs(output_dir, exist_ok=True)
                nlp.to_disk(output_dir)
            else:
                no_improve += 1

            # Early stopping if no improvement for 30 iterations
            if no_improve >= 50:
                print(f"[spaCy NER] Early stopping at iteration {iteration + 1}")
                break

    print(f"[spaCy NER] Best loss: {best_loss:.4f}")
    print(f"[spaCy NER] Model saved to {output_dir}")
    return nlp

if __name__ == "__main__":
    train_ner_model()