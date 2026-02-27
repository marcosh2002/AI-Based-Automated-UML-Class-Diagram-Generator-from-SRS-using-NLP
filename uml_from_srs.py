"""
AI-Based Automated UML Class Diagram Generator from SRS using NLP

Author: Sourav Chatterjee
Requirements:
    pip install spacy
    python -m spacy download en_core_web_sm

Run:
    python uml_from_srs.py
"""

import spacy
import re
from typing import List, Tuple, Dict

# Load spaCy model once
nlp = spacy.load("en_core_web_sm")


# ----------- Preprocessing -----------
def preprocess_text(text: str):
    return nlp(text)


# ----------- Utility: Singularize -----------
def singularize(word: str) -> str:
    if word.endswith("ies"):
        return word[:-3] + "y"
    elif word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


# ----------- Extract Classes & Attributes -----------
def extract_classes_and_attributes(doc):
    classes = set()
    attributes: Dict[str, set] = {}

    # Step 1: Detect class candidates (capitalized nouns)
    for token in doc:
        if token.pos_ == "NOUN" and token.text[0].isupper():
            classes.add(singularize(token.text))

    # Step 2: Detect attributes using "has" or "contains"
    for sent in doc.sents:
        match = re.match(r"A[n]? ([A-Z][a-zA-Z0-9_]*) (has|contains) (.+)", sent.text)
        if match:
            class_name = singularize(match.group(1))
            attr_text = match.group(3)

            attr_list = re.split(r" and |, ", attr_text)

            for attr in attr_list:
                attr = attr.strip().replace(".", "")
                attr_name = singularize(attr)

                if class_name not in attributes:
                    attributes[class_name] = set()

                attributes[class_name].add(attr_name)

                # Remove attribute from class list if mistakenly added
                if attr_name in classes:
                    classes.remove(attr_name)

    return classes, attributes


# ----------- Relationship Classification -----------
def classify_relationship(sentence: str) -> str:
    s = sentence.lower()

    if re.search(r"\bis a\b|\bare a\b", s):
        return "Inheritance"
    elif re.search(r"\bhas\b|\bcontains\b", s):
        return "Aggregation"
    else:
        return "Association"


# ----------- Extract Relationships -----------
def extract_relationships(doc, classes):
    relationships: List[Tuple[str, str, str, str]] = []

    for sent in doc.sents:
        subject = None
        obj = None
        verb = None

        for token in sent:
            if "subj" in token.dep_:
                subject = singularize(token.text)

            if "obj" in token.dep_:
                obj = singularize(token.text)

            if token.pos_ == "VERB":
                verb = token.lemma_

        # Standard relationship
        if subject and obj and verb:
            if subject in classes and obj in classes:
                rel_type = classify_relationship(sent.text)
                relationships.append((subject, verb, obj, rel_type))

        # Inheritance special pattern
        inheritance_match = re.match(
            r"A[n]? ([A-Z][a-zA-Z0-9_]*) is a[n]? ([A-Z][a-zA-Z0-9_]*)",
            sent.text,
        )

        if inheritance_match:
            child = singularize(inheritance_match.group(1))
            parent = singularize(inheritance_match.group(2))

            if child in classes and parent in classes:
                relationships.append((parent, "is_a", child, "Inheritance"))

    return relationships


# ----------- Generate PlantUML -----------
def generate_plantuml(classes, attributes, relationships):
    lines = ["@startuml"]

    # Add Classes
    for cls in classes:
        if cls in attributes and attributes[cls]:
            lines.append(f"class {cls} {{")
            for attr in attributes[cls]:
                lines.append(f"  {attr}")
            lines.append("}")
        else:
            lines.append(f"class {cls}")

    # Add Relationships
    for subj, rel, obj, rel_type in relationships:
        if rel_type == "Inheritance":
            lines.append(f"{subj} <|-- {obj}")
        elif rel_type == "Aggregation":
            lines.append(f"{subj} o-- {obj} : {rel}")
        else:
            lines.append(f"{subj} -- {obj} : {rel}")

    lines.append("@enduml")
    return "\n".join(lines)


# ----------- Confidence Score -----------
def calculate_confidence(num_classes: int, num_relationships: int) -> float:
    return round(num_relationships / (num_classes + 1), 2)


# ----------- MAIN -----------
def main():
    print("Enter your SRS (Press ENTER twice to finish):\n")

    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)

    srs_text = "\n".join(lines)

    doc = preprocess_text(srs_text)

    classes, attributes = extract_classes_and_attributes(doc)
    relationships = extract_relationships(doc, classes)

    print("\nDetected Classes:")
    for c in classes:
        print("-", c)

    print("\nDetected Attributes:")
    for cls, attrs in attributes.items():
        print(f"- {cls}: {', '.join(attrs)}")

    print("\nDetected Relationships:")
    for subj, rel, obj, rel_type in relationships:
        print(f"- {subj} {rel} {obj} [{rel_type}]")

    confidence = calculate_confidence(len(classes), len(relationships))
    print("\nConfidence Score:", confidence)

    plantuml_code = generate_plantuml(classes, attributes, relationships)

    with open("uml_diagram.puml", "w", encoding="utf-8") as f:
        f.write(plantuml_code)

    print("\nUML diagram saved as uml_diagram.puml")
    print("\nGenerated PlantUML Code:\n")
    print(plantuml_code)


if __name__ == "__main__":
    main()