"""Invented participants. None of them is a real person."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Persona:
    name: str
    role: str
    email: str
    background: str
    temperament: str
    bio: str
    # Students: skill, project and idea. Investors: interests and support.
    skill: str = ""
    project: str = ""
    experience: str = ""
    idea_title: str = ""
    idea_description: str = ""
    idea_category: str = ""
    sector: str = ""
    interests: str = ""
    support: str = ""

    @property
    def slug(self):
        return self.email.split("@")[0]


DOMAIN = "sim.upm-ideas.example"
PASSWORD = "Sim-Participant-7291!"
SKILLS = ["Energy modelling", "Python", "UX design", "Biomedical devices", "Data analysis", "Marketing"]


def _student(name, slug, **kwargs):
    return Persona(name, "student", f"{slug}@{DOMAIN}", **kwargs)


def _investor(name, slug, **kwargs):
    return Persona(name, "investor", f"{slug}@{DOMAIN}", **kwargs)


STUDENTS = [
    _student(
        "Marina Escudero", "marina-escudero",
        background="Third-year energy engineering student; first time on a start-up platform.",
        temperament="Careful; reads everything before clicking.",
        bio="Energy engineering student interested in efficient buildings.",
        skill="Energy modelling", project="Classroom heat-loss map", experience="Energy lab assistant",
        idea_title="Smart radiators for lecture halls",
        idea_description="Add-on valves that lower heating in empty lecture halls using the timetable.",
        idea_category="Sustainability"),
    _student(
        "Adrián Cabrera", "adrian-cabrera",
        background="Software engineering student who has shipped two side projects.",
        temperament="Quick; skims pages instead of reading them in full.",
        bio="Software engineering student who likes building small web products.",
        skill="Python", project="Timetable bot", experience="Backend intern",
        idea_title="Open lab finder",
        idea_description="Shows which computer labs have free seats right now.",
        idea_category="Technology"),
    _student(
        "Noa Fuentes", "noa-fuentes",
        background="Design engineering student with little technical vocabulary.",
        temperament="Curious; explores pages before deciding what to do.",
        bio="Design engineering student focused on inclusive products.",
        skill="UX design", project="Accessible campus signs", experience="Design studio volunteer",
        idea_title="Accessible campus routes",
        idea_description="Step-free routes between buildings, checked by students with reduced mobility.",
        idea_category="Social impact"),
    _student(
        "Iker Zabala", "iker-zabala",
        background="Biomedical engineering master's student with a working prototype.",
        temperament="Analytical; compares options before acting.",
        bio="Biomedical engineering student developing low-cost sensors.",
        skill="Biomedical devices", project="Breathing sensor", experience="Hospital innovation placement",
        idea_title="Low-cost breathing monitor",
        idea_description="A chest band that detects breathing problems during sleep.",
        idea_category="Health"),
    _student(
        "Paula Santamaría", "paula-santamaria",
        background="Data science student who tutors first-year students.",
        temperament="Organised; works in short sessions between classes.",
        bio="Data science student and peer tutor.",
        skill="Data analysis", project="Exam question analyser", experience="Peer tutor",
        idea_title="Adaptive maths practice",
        idea_description="Chooses the next exercise from each student's past mistakes.",
        idea_category="Education"),
]

INVESTORS = [
    _investor(
        "Beatriz Olmedo", "beatriz-olmedo", sector="Sustainability",
        background="Runs a small climate fund and reviews dozens of proposals a week.",
        temperament="Direct; looks for numbers.",
        bio="Partner at a small climate fund.", interests="Sustainability, Clean energy",
        support="Seed funding and mentoring", experience="Ten years in energy finance", project="Solar cooperatives"),
    _investor(
        "Ricardo Navas", "ricardo-navas", sector="Technology",
        background="Former software founder, now a business angel.",
        temperament="Quick; used to trying new products.",
        bio="Former founder investing in early software.", interests="Software, Artificial intelligence",
        support="Seed funding and technical advice", experience="Founded two software companies", project="Booking platform"),
    _investor(
        "Inés Quiroga", "ines-quiroga", sector="Health",
        background="Hospital innovation manager, not comfortable with new websites.",
        temperament="Careful; reads instructions twice.",
        bio="Hospital innovation manager.", interests="Health, Medical devices",
        support="Clinical validation and mentoring", experience="Hospital innovation unit", project="Remote monitoring pilot"),
    _investor(
        "Tomás Berenguer", "tomas-berenguer", sector="Education",
        background="Retired head teacher mentoring education start-ups.",
        temperament="Patient; takes time with each page.",
        bio="Former head teacher mentoring education projects.", interests="Education, Learning tools",
        support="Mentoring and school pilots", experience="Thirty years in schools", project="Reading programme"),
    _investor(
        "Helena Duarte", "helena-duarte", sector="Finance",
        background="Corporate venture analyst in banking.",
        temperament="Methodical; goes through pages in order.",
        bio="Corporate venture analyst.", interests="Fintech, Payments",
        support="Corporate pilots", experience="Banking innovation", project="Payments accelerator"),
]
PERSONAS = STUDENTS + INVESTORS
BY_NAME = {persona.name: persona for persona in PERSONAS}
