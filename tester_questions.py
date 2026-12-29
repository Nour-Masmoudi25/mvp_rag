#!/usr/bin/env python3
"""Envoie les questions du fichier questions_test.md au chatbot et affiche les réponses.
Usage : python tester_questions.py http://localhost:5678/webhook/rh-chat
Dépendance : pip install requests"""
import re, sys, requests

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5678/webhook/rh-chat"
rows = []
for ligne in open("questions_test.md", encoding="utf-8"):
    cells = [c.strip() for c in ligne.strip().strip("|").split("|")]
    if len(cells) >= 3 and re.fullmatch(r"D?\d+", cells[0]) and re.fullmatch(r"\d\d", cells[2]):
        rows.append((cells[0], cells[1], cells[2], cells[3] if len(cells) > 3 else ""))
for num, q, doc, attendu in rows:
    r = requests.post(url, json={"question": q}, timeout=120).json()
    print(f"\n#{num}  {q}\n  attendu : doc {doc} {('— ' + attendu) if attendu else ''}")
    print(f"  réponse : {r.get('answer')}\n  sources : {r.get('sources')}  transmis au RH : {r.get('escalated')}")
