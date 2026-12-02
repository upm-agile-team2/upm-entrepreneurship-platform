"""Load sample investor profiles for the H4 experiment (T79, #132; US035).

    python manage.py seed_demo_investors           # create the sample investors (safe to run again)
    python manage.py seed_demo_investors --report  # who contacted them during the experiment
    python manage.py seed_demo_investors --remove  # delete them again
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import InvestorInterest, InvestorProfile
from chat.models import Message

DEMO_EMAIL_DOMAIN = "demo.upm-ideas.example"
DEMO_INVESTOR_KEY_PREFIX = "seed_demo_investors:investor:"

# The sample project need used in the experiment script: a sustainability prototype
# looking for funding and mentoring. Two investors match it; the others do not, so
# choosing the right one is a real decision for the participant.
SAMPLE_NEED = "Sustainability prototype looking for funding and mentoring"

# (key, name, interests, bio, experience, past projects, support offered, matches the sample need)
DEMO_INVESTORS = [
    ("elena.vidal", "Elena Vidal", ["Sustainability", "Clean energy"],
     "Partner at a seed fund that backs climate and circular-economy start-ups.",
     "12 years in renewable energy companies; now invests in early-stage green technology.",
     "Seed rounds for a solar micro-grid start-up and a battery recycling company.",
     "Seed funding (20k–100k EUR) and monthly mentoring sessions.", True),
    ("pablo.navarro", "Pablo Navarro", ["Sustainability", "Circular economy"],
     "Business angel and former operations director in the waste-management sector.",
     "Led circular-economy projects for municipalities and large retailers.",
     "Mentored three university spin-offs on recycling and reuse.",
     "Mentoring and introductions to industry partners; small angel tickets.", True),
    ("irene.costa", "Irene Costa", ["Finance", "Fintech"],
     "Angel investor focused on financial products for young people.",
     "Former product lead at a digital bank.",
     "Invested in a budgeting app and a micro-insurance platform.",
     "Funding and product strategy for fintech teams.", False),
    ("david.kim", "David Kim", ["Health", "Medtech"],
     "Medical doctor and investor in digital health.",
     "Clinical work and five years advising health-tech start-ups.",
     "Advisor to a remote-monitoring device and a mental-health app.",
     "Technical and regulatory advice for health products.", False),
    ("laura.mendez", "Laura Méndez", ["Education", "EdTech"],
     "Founder of an online-learning company, now mentoring education start-ups.",
     "Built and sold a language-learning platform.",
     "Mentored student teams in two university accelerators.",
     "Mentoring on go-to-market for education products.", False),
    ("nadia.rahman", "Nadia Rahman", ["Artificial intelligence", "Technology"],
     "Investor in deep-tech and AI start-ups.",
     "Machine-learning engineer for eight years before joining a venture fund.",
     "Pre-seed rounds for computer-vision and NLP companies.",
     "Funding and technical due diligence for AI products.", False),
]


def demo_email(key):
    return f"{key}@{DEMO_EMAIL_DOMAIN}"


def demo_key(key):
    return f"{DEMO_INVESTOR_KEY_PREFIX}{key}"


class Command(BaseCommand):
    help = "Load sample investor profiles for the H4 experiment, report contacts with --report, or remove them with --remove."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--remove", action="store_true", help="Delete the sample investors and their profiles.")
        group.add_argument("--report", action="store_true", help="Show which students sent a message to each sample investor.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["remove"]:
            self.remove()
        elif options["report"]:
            self.report()
        else:
            self.seed()

    def seed(self):
        User = get_user_model()
        created_investors = 0
        for key, name, interests, bio, experience, past_projects, support, _ in DEMO_INVESTORS:
            investor, created = User.objects.get_or_create(
                demo_key=demo_key(key),
                defaults={"email": demo_email(key), "name": name, "role": User.Role.INVESTOR},
            )
            created_investors += created
            if investor.has_usable_password():
                investor.set_unusable_password()
                investor.save(update_fields=["password"])
            profile, profile_created = InvestorProfile.objects.get_or_create(
                user=investor,
                defaults={
                    "bio": bio,
                    "experience": experience,
                    "past_projects": past_projects,
                    "support_offers": support,
                },
            )
            if profile_created:
                profile.interests.set([
                    InvestorInterest.objects.get_or_create(
                        normalized_name=interest.casefold(), defaults={"name": interest}
                    )[0]
                    for interest in interests
                ])

        self.stdout.write(self.style.SUCCESS(
            f"Created {created_investors} sample investors "
            f"({len(DEMO_INVESTORS) - created_investors} already existed)."
        ))

    def report(self):
        User = get_user_model()
        investors = {inv.demo_key: inv for inv in User.objects.filter(
            demo_key__in=[demo_key(key) for key, *_ in DEMO_INVESTORS]
        )}
        if not investors:
            self.stdout.write("No sample investors found. Run the command without options first.")
            return

        students_by_investor = {}
        for key, name, *_, matches in DEMO_INVESTORS:
            investor = investors.get(demo_key(key))
            if investor is None:
                continue
            senders = (
                Message.objects.filter(
                    conversation__participants=investor,
                    sender__role=User.Role.STUDENT,
                )
                .values_list("sender__email", flat=True)
                .distinct()
            )
            students_by_investor[key] = set(senders)
            label = "matches the sample need" if matches else "does not match"
            self.stdout.write(f"{name} ({label}): {len(students_by_investor[key])} student(s) sent a message")

        matching_keys = {key for key, *_, matches in DEMO_INVESTORS if matches}
        contacted_matching = set().union(*(students_by_investor.get(k, set()) for k in matching_keys))
        contacted_any = set().union(*students_by_investor.values())
        self.stdout.write(
            f"Students who contacted a matching investor: {len(contacted_matching)}; "
            f"students who contacted any sample investor: {len(contacted_any)}."
        )

    def remove(self):
        User = get_user_model()
        demo_investors = User.objects.filter(
            demo_key__in=[demo_key(key) for key, *_ in DEMO_INVESTORS]
        )
        deleted = demo_investors.count()
        demo_investors.delete()
        self.stdout.write(self.style.SUCCESS(f"Removed {deleted} sample investors and their profiles."))
