from datasets import load_dataset
from app.ner.train_data import TRAIN_DATA
import json

# ─── Label Mapping from jjzha/jobstack to our labels ─────────────────────────

LABEL_MAP = {
    "B-SKILL": "SKILL",
    "I-SKILL": "SKILL",
    "B-DEGREE": "DEGREE",
    "I-DEGREE": "DEGREE",
    "B-JOB_TITLE": "JOB_TITLE",
    "I-JOB_TITLE": "JOB_TITLE",
    "B-COMPANY": "INSTITUTION",
    "I-COMPANY": "INSTITUTION",
    "B-UNIVERSITY": "INSTITUTION",
    "I-UNIVERSITY": "INSTITUTION",
}

def convert_jobstack_to_spacy(max_examples: int = 300) -> list:
    print("[Data Prep] Loading jjzha/jobstack dataset...")
    
    try:
        dataset = load_dataset("jjzha/jobstack", split="train")
        print(f"[Data Prep] Loaded {len(dataset)} examples")
    except Exception as e:
        print(f"[Data Prep] Failed to load dataset: {e}")
        return []

    spacy_data = []
    count = 0

    for item in dataset:
        if count >= max_examples:
            break

        tokens = item.get("tokens", [])
        ner_tags = item.get("ner_tags", [])
        tag_names = item.get("ner_tags", [])

        if not tokens or not ner_tags:
            continue

        # Reconstruct text and entities
        text = " ".join(tokens)
        entities = []
        current_pos = 0
        current_entity = None
        current_start = 0
        current_label = None

        for i, (token, tag) in enumerate(zip(tokens, ner_tags)):
            token_start = text.index(token, current_pos) if token in text[current_pos:] else current_pos
            token_end = token_start + len(token)

            # Map tag to our label
            tag_str = str(tag)
            mapped_label = None
            for key, val in LABEL_MAP.items():
                if key in tag_str or tag_str == key:
                    mapped_label = val
                    break

            if mapped_label:
                if current_entity is None:
                    current_entity = token
                    current_start = token_start
                    current_label = mapped_label
                else:
                    current_entity += " " + token
            else:
                if current_entity is not None:
                    entity_end = current_start + len(current_entity)
                    entities.append((current_start, entity_end, current_label))
                    current_entity = None

            current_pos = token_end

        if entities:
            spacy_data.append((text, {"entities": entities}))
            count += 1

    print(f"[Data Prep] Converted {len(spacy_data)} examples")
    return spacy_data

# ─── Nepali Specific Training Data ───────────────────────────────────────────

NEPALI_TRAIN_DATA = [
    # Institutions
    ("Nepal College of Information Technology Balkumari Lalitpur",
     {"entities": [(0, 42, "INSTITUTION")]}),
    ("Pokhara University affiliated college",
     {"entities": [(0, 17, "INSTITUTION")]}),
    ("Tribhuvan University Kirtipur Kathmandu",
     {"entities": [(0, 20, "INSTITUTION")]}),
    ("Kathmandu University Dhulikhel",
     {"entities": [(0, 20, "INSTITUTION")]}),
    ("Purbanchal University Faculty of Engineering",
     {"entities": [(0, 21, "INSTITUTION")]}),
    ("Shikshadeep College Biratnagar Morang",
     {"entities": [(0, 19, "INSTITUTION")]}),
    ("St Xaviers College Kathmandu",
     {"entities": [(0, 18, "INSTITUTION")]}),
    ("Deerwalk Institute of Technology",
     {"entities": [(0, 31, "INSTITUTION")]}),

    # Degrees
    ("Bachelor of Engineering in Software Engineering",
     {"entities": [(0, 26, "DEGREE"), (30, 50, "SKILL")]}),
    ("Bachelor of Engineering in Computer Engineering",
     {"entities": [(0, 26, "DEGREE"), (30, 50, "SKILL")]}),
    ("Bachelor of Science in Computer Science",
     {"entities": [(0, 22, "DEGREE"), (26, 42, "SKILL")]}),
    ("NEB Plus Two Science stream",
     {"entities": [(0, 14, "DEGREE")]}),
    ("Intermediate in Science EPCM",
     {"entities": [(0, 22, "DEGREE")]}),
    ("Master of Science in Information Technology",
     {"entities": [(0, 18, "DEGREE"), (22, 46, "SKILL")]}),

    # Nepali Companies
    ("Leapfrog Technology Kathmandu Nepal",
     {"entities": [(0, 18, "INSTITUTION")]}),
    ("Fusemachines Nepal AI company",
     {"entities": [(0, 14, "INSTITUTION")]}),
    ("Cotiviti Nepal healthcare analytics",
     {"entities": [(0, 13, "INSTITUTION")]}),
    ("Yomari Inc software company Nepal",
     {"entities": [(0, 9, "INSTITUTION")]}),
    ("CloudFactory Nepal data processing",
     {"entities": [(0, 17, "INSTITUTION")]}),
    ("F1Soft International fintech Nepal",
     {"entities": [(0, 19, "INSTITUTION")]}),
    ("Websurfer Nepal web development",
     {"entities": [(0, 14, "INSTITUTION")]}),
    ("Danphe Software Labs Kathmandu",
     {"entities": [(0, 19, "INSTITUTION")]}),

    # Nepali Job Portals & Tools
    ("Merojob Nepal job portal",
     {"entities": [(0, 7, "TOOL")]}),
    ("Hamrojob recruitment platform Nepal",
     {"entities": [(0, 8, "TOOL")]}),

    # Tech Skills common in Nepal
    ("PHP Laravel MySQL web development",
     {"entities": [(0, 3, "LANGUAGE"), (4, 10, "TOOL"), (11, 16, "TOOL")]}),
    ("React js frontend JavaScript developer",
     {"entities": [(0, 8, "TOOL"), (18, 28, "LANGUAGE")]}),
    ("Python Django REST API backend",
     {"entities": [(0, 6, "LANGUAGE"), (7, 13, "TOOL"), (14, 22, "SKILL")]}),
    ("Node js Express MongoDB backend developer",
     {"entities": [(0, 7, "TOOL"), (11, 18, "TOOL"), (19, 26, "TOOL")]}),
    ("Flutter Dart mobile application developer",
     {"entities": [(0, 7, "TOOL"), (8, 12, "LANGUAGE")]}),
    ("AWS Cloud Foundations certified developer",
     {"entities": [(0, 3, "TOOL"), (4, 20, "SKILL")]}),
    ("Docker Kubernetes DevOps engineer Nepal",
     {"entities": [(0, 6, "TOOL"), (7, 17, "TOOL"), (18, 24, "SKILL")]}),
    ("Git GitHub version control collaboration",
     {"entities": [(0, 3, "TOOL"), (4, 10, "TOOL")]}),
    ("MySQL PostgreSQL database administrator",
     {"entities": [(0, 5, "TOOL"), (6, 16, "TOOL")]}),
    ("TailwindCSS Bootstrap responsive design",
     {"entities": [(0, 11, "TOOL"), (12, 21, "TOOL")]}),

    # Action verbs for behavioral traits
    ("Led a team of five developers to build microservices",
     {"entities": [(0, 3, "SKILL")]}),
    ("Managed cross functional team of eight engineers",
     {"entities": [(0, 7, "SKILL")]}),
    ("Optimized database queries reducing response time by forty percent",
     {"entities": [(0, 8, "SKILL")]}),
    ("Developed RESTful API for mobile application",
     {"entities": [(0, 9, "SKILL"), (10, 21, "SKILL")]}),
    ("Presented project at NCIT Hackfest 2024",
     {"entities": [(0, 9, "SKILL")]}),
    ("Collaborated with cross functional teams on agile projects",
     {"entities": [(0, 12, "SKILL")]}),
    ("Architected scalable microservices using Docker and Kubernetes",
     {"entities": [(0, 10, "SKILL"), (21, 27, "TOOL"), (32, 42, "TOOL")]}),
    ("Debugged and resolved critical production issues",
     {"entities": [(0, 7, "SKILL")]}),
    ("Documented API endpoints using Swagger and Postman",
     {"entities": [(0, 10, "SKILL"), (31, 38, "TOOL"), (43, 50, "TOOL")]}),
    ("Mentored junior developers in React and Laravel",
     {"entities": [(0, 8, "SKILL"), (31, 36, "TOOL"), (41, 47, "TOOL")]}),

    # Certifications common in Nepal
    ("AWS Academy Cloud Foundations graduate",
     {"entities": [(0, 3, "TOOL"), (4, 28, "SKILL")]}),
    ("Microsoft Azure Fundamentals certified",
     {"entities": [(0, 9, "TOOL"), (10, 26, "SKILL")]}),
    ("Google Associate Cloud Engineer certified",
     {"entities": [(0, 6, "TOOL"), (7, 30, "SKILL")]}),
    ("Cisco CCNA networking certified professional",
     {"entities": [(0, 5, "TOOL"), (6, 10, "SKILL")]}),
]

def get_combined_training_data() -> list:
    print("[Data Prep] Loading HuggingFace dataset...")
    hf_data = convert_jobstack_to_spacy(max_examples=300)

    print("[Data Prep] Combining with Nepali specific data...")
    combined = hf_data + TRAIN_DATA + NEPALI_TRAIN_DATA

    print(f"[Data Prep] Total training examples: {len(combined)}")
    return combined

if __name__ == "__main__":
    data = get_combined_training_data()
    print(f"Ready to train with {len(data)} examples!")