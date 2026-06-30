from pathlib import Path
import json
import csv

BASE = Path("sample_inputs")
BASE.mkdir(exist_ok=True)

candidates = [
    {
        "id": "candidate_001",
        "name": "Riya Sharma",
        "email": "riya.old@gmail.com",
        "phone": "9876543210",
        "title": "Software Developer",
        "skills": ["Java", "Spring Boot"],
        "notes_email": "riya.sharma@gmail.com",
        "notes_phone": "+91 98765 43210",
        "resume_email": "riya.sharma@gmail.com",
        "resume_phone": "+91 9876543210",
        "city": "Bangalore",
    },
    {
        "id": "candidate_002",
        "name": "Arjun Menon",
        "email": "arjun.old@gmail.com",
        "phone": "9988776655",
        "title": "Backend Engineer",
        "skills": ["Python", "Django"],
        "notes_email": "arjun.menon@gmail.com",
        "notes_phone": "9988776655",
        "resume_email": "arjun.menon@gmail.com",
        "resume_phone": "9988776655",
        "city": "Chennai",
    },
    {
        "id": "candidate_003",
        "name": "Sneha Rao",
        "email": "sneha@gmail.com",
        "phone": "9123456789",
        "title": "Full Stack Developer",
        "skills": ["Java", "Java", "React", "React"],
        "notes_email": "sneha@gmail.com",
        "notes_phone": "(91234)-56789",
        "resume_email": "sneha@gmail.com",
        "resume_phone": "91234 56789",
        "city": "Bangalore",
    },
    {
        "id": "candidate_004",
        "name": "Rahul Verma",
        "email": "rahul@gmail.com",
        "phone": "919876543210",
        "title": "Data Engineer",
        "skills": ["SQL", "Spark"],
        "notes_email": "rahul@gmail.com",
        "notes_phone": "+91 98765 43210",
        "resume_email": "rahul@gmail.com",
        "resume_phone": "98765-43210",
        "city": "Mumbai",
    },
    {
        "id": "candidate_005",
        "name": "Priya Nair",
        "email": "priya@gmail.com",
        "phone": "9988112233",
        "title": "DevOps Engineer",
        "skills": ["AWS", "Docker"],
        "notes_email": "priya@gmail.com",
        "notes_phone": "9988112233",
        "resume_email": "",
        "resume_phone": "9988112233",
        "city": "Delhi",
    },
    {
        "id": "candidate_006",
        "name": "Karan Gupta",
        "email": "karan@gmail.com",
        "phone": "9876541230",
        "title": "Frontend Developer",
        "skills": ["JS", "ReactJS"],
        "notes_email": "karan@gmail.com",
        "notes_phone": "+91 98765 41230",
        "resume_email": "karan@gmail.com",
        "resume_phone": "+91 9876541230",
        "notes_location": "Currently located in Chennai.",
    },
    {
        "id": "candidate_007",
        "name": "Ananya Iyer",
        "email": "ananya@gmail.com",
        "phone": "9887766554",
        "title": "QA Engineer",
        "skills": ["Selenium"],
        "notes_email": "ananya@gmail.com",
        "notes_phone": "9887766554",
        "resume_email": "ananya@gmail.com",
        "resume_phone": "9887766554",
        "city": "New York",
    },
    {
        "id": "candidate_008",
        "name": "Deepak S",
        "email": "deepak@gmail.com",
        "phone": "9998887776",
        "title": "Software Engineer",
        "skills": ["Java"],
        "notes_email": "deepak@gmail.com",
        "notes_phone": "9998887776",
        "resume_email": "deepak@gmail.com",
        "resume_phone": "9876543211",
        "city": "Chennai",
    },
    {
        "id": "candidate_009",
        "name": "Harini Raj",
        "email": "harini@gmail.com",
        "phone": "9871234567",
        "title": "Data Analyst",
        "skills": [],
        "notes_email": "harini@gmail.com",
        "notes_phone": "9871234567",
        "resume_email": "harini@gmail.com",
        "resume_phone": "9871234567",
        "city": "Delhi",
    },
    {
        "id": "candidate_010",
        "name": "Vikram P",
        "email": "vikram.gmail.com",
        "phone": "9988771122",
        "title": "ML Engineer",
        "skills": ["Python"],
        "notes_email": "vikram@gmail.com",
        "notes_phone": "9988771122",
        "resume_email": "vikram@gmail.com",
        "resume_phone": "9988771122",
        "city": "Mumbai",
    },

    {
        "id": "candidate_011",
        "name": "Mohit Sharma",
        "email": "mohit@gmail.com",
        "phone": "9000000011",
        "title": "Cloud Engineer",
        "skills": ["AWS", "Docker"],
        "notes_email": "mohit@gmail.com",
        "notes_phone": "9000000011",
        "resume_email": "mohit@gmail.com",
        "resume_phone": "9000000011",
        "city": "Bangalore",
    },
    {
        "id": "candidate_012",
        "name": "Nisha Reddy",
        "email": "nisha.old@gmail.com",
        "phone": "9000000012",
        "title": "Backend Engineer",
        "skills": ["Python", "Django"],
        "notes_email": "nisha.reddy@gmail.com",
        "notes_phone": "+91 90000 00012",
        "resume_email": "nisha.reddy@gmail.com",
        "resume_phone": "+91 9000000012",
        "city": "Delhi",
    },
    {
        "id": "candidate_013",
        "name": "Pooja Singh",
        "email": "pooja@gmail.com",
        "phone": "9000000013",
        "title": "Data Engineer",
        "skills": ["SQL", "Spark"],
        "notes_email": "pooja@gmail.com",
        "notes_phone": "9000000013",
        "resume_email": "pooja@gmail.com",
        "resume_phone": "9000000013",
        "city": "Delhi",
    },
    {
        "id": "candidate_014",
        "name": "Rohan Kulkarni",
        "email": "rohan@gmail.com",
        "phone": "9000000014",
        "title": "Java Developer",
        "skills": ["Java", "Spring Boot"],
        "notes_email": "rohan@gmail.com",
        "notes_phone": "9000000014",
        "resume_email": "rohan@gmail.com",
        "resume_phone": "9000000014",
        "city": "Mumbai",
    },
    {
        "id": "candidate_015",
        "name": "Isha Patel",
        "email": "isha.old@gmail.com",
        "phone": "9000000015",
        "title": "Frontend Engineer",
        "skills": ["React", "JavaScript"],
        "notes_email": "isha.patel@gmail.com",
        "notes_phone": "9000000015",
        "resume_email": "isha.patel@gmail.com",
        "resume_phone": "9000000015",
        "city": "Chennai",
    },
    {
        "id": "candidate_016",
        "name": "Sanjay Kumar",
        "email": "sanjay@gmail.com",
        "phone": "9000000016",
        "title": "ML Engineer",
        "skills": ["Python", "Machine Learning"],
        "notes_email": "sanjay@gmail.com",
        "notes_phone": "9000000016",
        "resume_email": "sanjay@gmail.com",
        "resume_phone": "9000000016",
        "city": "Bangalore",
    },
    {
        "id": "candidate_017",
        "name": "Meera Joshi",
        "email": "meera@gmail.com",
        "phone": "9000000017",
        "title": "QA Engineer",
        "skills": ["Selenium"],
        "notes_email": "meera@gmail.com",
        "notes_phone": "9000000017",
        "resume_email": "",
        "resume_phone": "9000000017",
        "city": "Mumbai",
    },
    {
        "id": "candidate_018",
        "name": "Aman Verma",
        "email": "aman@gmail.com",
        "phone": "9000000018",
        "title": "Software Engineer",
        "skills": ["Java", "SQL"],
        "notes_email": "aman@gmail.com",
        "notes_phone": "9000000018",
        "resume_email": "aman@gmail.com",
        "resume_phone": "9000000019",
        "city": "Chennai",
    },
    {
        "id": "candidate_019",
        "name": "Kavya Nair",
        "email": "kavya@gmail.com",
        "phone": "9000000019",
        "title": "DevOps Engineer",
        "skills": [],
        "notes_email": "kavya@gmail.com",
        "notes_phone": "9000000019",
        "resume_email": "kavya@gmail.com",
        "resume_phone": "9000000019",
        "city": "Delhi",
    },
    {
        "id": "candidate_020",
        "name": "Varun Menon",
        "email": "varun.gmail.com",
        "phone": "9000000020",
        "title": "Data Scientist",
        "skills": ["Python"],
        "notes_email": "varun@gmail.com",
        "notes_phone": "9000000020",
        "resume_email": "varun@gmail.com",
        "resume_phone": "9000000020",
        "city": "New York",
    },
]

# -------------------------------
# Introduce varying data quality
# -------------------------------

# candidate 002 - conflicting email
candidates[1]["notes_email"] = "arjun.latest@gmail.com"
candidates[1]["resume_email"] = "arjun.latest@gmail.com"

# candidate 003 - duplicate skills
candidates[2]["skills"] = [
    "Java",
    "Java",
    "React",
    "React",
    "Spring Boot",
]

# candidate 005 - missing resume email
candidates[4]["resume_email"] = ""

# candidate 008 - conflicting phone
candidates[7]["resume_phone"] = "9876543211"

# candidate 009 - empty skills
candidates[8]["skills"] = []

# candidate 010 - invalid ATS email
candidates[9]["email"] = "vikram.gmail.com"

# candidate 011 - sparse profile
candidates[10]["skills"] = []
candidates[10]["resume_email"] = ""
candidates[10]["resume_phone"] = ""

# candidate 013 - missing phone in resume
candidates[12]["resume_phone"] = ""

# candidate 014 - extra skills only in notes
candidates[13]["notes_skills"] = "Java, Spring Boot, SQL"

# candidate 015 - duplicate skills
candidates[14]["skills"] = [
    "React",
    "JavaScript",
    "React",
]

# candidate 016 - missing recruiter email
candidates[15]["notes_email"] = ""

# candidate 017 - low confidence profile
candidates[16]["skills"] = []
candidates[16]["resume_email"] = ""

# candidate 018 - phone conflict
candidates[17]["resume_phone"] = "9000000099"

# candidate 020 - invalid ATS email
candidates[19]["email"] = "varun.gmail.com"

manifest = []

for c in candidates:
    folder = BASE / c["id"]
    folder.mkdir(parents=True, exist_ok=True)

    ats = {
        "candidate_name": c["name"],
        "contact_email": c["email"],
        "contact_phone": c["phone"],
        "headline_text": c["title"],
        "skill_tags": c["skills"],
        "work_history": [],
        "schools": [],
    }

    with open(folder / "ats_blob.json", "w", encoding="utf-8") as f:
        json.dump(ats, f, indent=2)

    with open(folder / "recruiter_export.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["name", "email", "phone", "current_company", "title"]
        )
        writer.writerow(
            [
                c["name"],
                c["notes_email"],
                c["notes_phone"],
                "ABC Pvt Ltd",
                c["title"],
            ]
        )

    notes = f"""
Spoke with {c['name']}.

Email: {c['notes_email']}
Phone: {c['notes_phone']}

Strong in {c.get('notes_skills', ", ".join(c['skills']))}.
{c.get('notes_location', '')}
""".strip()

    with open(folder / "recruiter_notes.txt", "w", encoding="utf-8") as f:
        f.write(notes)

    resume_location = ""
    if "city" in c:
        resume_location = f"Currently located in {c['city']}."

    resume = f"""
{c['name']}
{c['title']}

Email: {c['resume_email']}
Phone: {c['resume_phone']}

Skills:
{", ".join(c['skills'])}

3 years of experience.
{resume_location}
""".strip()

    with open(folder / "resume.txt", "w", encoding="utf-8") as f:
        f.write(resume)

    manifest.append(
        {
            "candidate_id": c["id"],
            "sources": [
                str(folder / "ats_blob.json"),
                str(folder / "recruiter_export.csv"),
                str(folder / "recruiter_notes.txt"),
                str(folder / "resume.txt"),
            ],
        }
    )

with open("batch_manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print("Generated 20 sample candidates.")