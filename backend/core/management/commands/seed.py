"""
Seed synthetic data for SAFE-ALERT
Cambanac (upland, ~621 residents, 5 evac centers, high-risk: landslide/ground shaking/typhoon)
Poblacion (coastal, ~2,106 residents, 7 evac centers, high-risk: storm surge/liquefaction/ground shaking/tsunami/typhoon)
"""
import random
import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal

User = get_user_model()

PUROKS_CAMBANAC = [f"Purok {i}" for i in range(1, 7)]  # 6 puroks
PUROKS_POBLACION = [f"Purok {i}" for i in range(1, 9)]  # 8 puroks

HOUSE_MATERIALS = ['Concrete','Mixed','Light','Salvaged']
ROOF_MATERIALS = ['GI Sheet','Cogon','Mixed','Concrete']
HAZARD_ZONES = ['High','Medium','Low']

FIRST_NAMES = ["Juan","Maria","Jose","Ana","Pedro","Luz","Carlos","Elena","Miguel","Sofia","Ramon","Teresa","Alberto","Celia","Fernando","Lourdes","Roberto","Isabel","Antonio","Dolores","Emilio","Concepcion","Vicente","Rosario","Manuel","Beatriz","Francisco","Carmen","Jorge","Victoria"]
LAST_NAMES = ["Dela Cruz","Santos","Reyes","Garcia","Mendoza","Villanueva","Torres","Ramos","Castro","Flores","Gonzales","Rivera","Aquino","Bautista","Cruz","Navarro","Miranda","Lopez","Domingo","Salazar","Perez","Ortega","Valdez","Morales","Fernandez","Jimenez","Herrera","Aguilar","Santiago","Baclay"]

STREETS = ["Rizal St","Bonifacio St","Mabini St","Quezon Ave","Del Pilar St","Luna St","Burgos St","Sikatuna St","Gallares St","Bohol Circumferential Rd"]

def rnd_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def rnd_phone():
    # Philippine mobile: 09xx xxx xxxx
    return f"09{random.randint(10,99)}{random.randint(1000000,9999999)}"

class Command(BaseCommand):
    help = "Seed SAFE-ALERT synthetic data for Cambanac and Poblacion"

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before seeding')

    def handle(self, *args, **options):
        from core.models import Barangay, Disaster
        from households.models import Household, HouseholdMember, VulnerabilityIndicator
        from households.cart_service import classify_household
        from evacuation.models import EvacuationCenter
        from maps_app.models import HazardMap
        from announcements.models import Announcement, AnnouncementCategory
        from accounts.models import EmergencyContact

        if options['clear']:
            self.stdout.write("Clearing existing data...")
            EmergencyContact.objects.all().delete()
            AnnouncementCategory.objects.all().delete()
            Announcement.objects.all().delete()
            HazardMap.objects.all().delete()
            EvacuationCenter.objects.all().delete()
            VulnerabilityIndicator.objects.all().delete()
            HouseholdMember.objects.all().delete()
            Household.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            Barangay.objects.all().delete()

        random.seed(2026)

        # Barangays
        cambanac, _ = Barangay.objects.get_or_create(
            name="Cambanac",
            defaults={"municipality":"Baclayon","province":"Bohol","contact_number":"038-540-1234"}
        )
        poblacion, _ = Barangay.objects.get_or_create(
            name="Poblacion",
            defaults={"municipality":"Baclayon","province":"Bohol","contact_number":"038-540-5678"}
        )
        self.stdout.write(f"Barangays: {cambanac.name}, {poblacion.name}")

        # Users - create 6 roles per barangay plus MDRRMO
        users_to_create = [
            # Cambanac
            ("secretary_cambanac","Barangay Secretary", cambanac, None, "09123450001"),
            ("chair_cambanac","BDRRMC Chairperson", cambanac, None, "09123450002"),
            ("kagawad_cambanac","Barangay Kagawad-Tanod", cambanac, None, "09123450003"),
            ("bhw_cambanac_p1","Barangay Healthworker", cambanac, "Purok 1", "09123450004"),
            ("bhw_cambanac_p2","Barangay Healthworker", cambanac, "Purok 2", "09123450005"),
            ("resident_cambanac","Resident", cambanac, None, "09123450006"),
            # Poblacion
            ("secretary_poblacion","Barangay Secretary", poblacion, None, "09123450007"),
            ("chair_poblacion","BDRRMC Chairperson", poblacion, None, "09123450008"),
            ("kagawad_poblacion","Barangay Kagawad-Tanod", poblacion, None, "09123450009"),
            ("bhw_poblacion_p1","Barangay Healthworker", poblacion, "Purok 1", "09123450010"),
            ("bhw_poblacion_p3","Barangay Healthworker", poblacion, "Purok 3", "09123450011"),
            ("resident_poblacion","Resident", poblacion, None, "09123450012"),
            # MDRRMO
            ("mdrrmo_officer","MDRRMO Officer", None, None, "09123450013"),
        ]
        created_users = {}
        for username, role, barangay, purok, phone in users_to_create:
            u, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@safeme.baclayon.gov.ph",
                    "role": role,
                    "status": "Active",
                    "barangay": barangay,
                    "assigned_purok": purok,
                    "contact_number": phone,
                    "is_active": True,
                }
            )
            if created:
                u.set_password("safeme123")
                u.save()
                self.stdout.write(f"Created user {username} ({role})")
            created_users[username] = u

        # also create superuser
        if not User.objects.filter(username="admin").exists():
            admin = User.objects.create_superuser(username="admin", password="admin123", email="admin@safeme.local", role="Barangay Secretary", barangay=cambanac, contact_number="09123459999")
            self.stdout.write("Created superuser admin/admin123")

        # Emergency contacts
        for b in [cambanac, poblacion]:
            contacts = [
                (b, f"MDRRMO Baclayon", "MDRRMO", "MDRRMO", "038-540-9001", "mdrrmo@baclayon.gov.ph"),
                (b, f"BFP Baclayon", "Bureau of Fire Protection", "BFP", "038-540-9002", "bfp@baclayon.gov.ph"),
                (b, f"PNP Baclayon", "Philippine National Police", "PNP", "038-540-9003", "pnp@baclayon.gov.ph"),
                (b, f"{b.name} Health Center", "RHU", "Health Worker", "038-540-9004", "rhu@baclayon.gov.ph"),
                (b, f"{b.name} Barangay Hall", "Barangay", "Barangay Secretary", b.contact_number, f"{b.name.lower()}@baclayon.gov.ph"),
            ]
            for barangay, name, org, role, phone, email in contacts:
                EmergencyContact.objects.get_or_create(
                    barangay=barangay, name=name,
                    defaults={"organization":org,"role":role,"contact_number":phone,"email":email,"is_active":True}
                )

        # Evacuation Centers
        # Cambanac: 5 centers (upland)
        cambanac_centers = [
            ("Cambanac Barangay Hall", "Purok 1, Cambanac", 80, "Juan Dela Cruz"),
            ("Cambanac Elementary School", "Purok 2, Cambanac", 150, "Maria Santos"),
            ("Cambanac Covered Court", "Purok 3, Cambanac", 200, "Pedro Reyes"),
            ("Cambanac Health Center", "Purok 4, Cambanac", 50, "Ana Garcia"),
            ("Cambanac Chapel Evacuation Area", "Purok 5, Cambanac", 60, "Luz Mendoza"),
        ]
        # Poblacion: 7 centers (coastal)
        poblacion_centers = [
            ("Poblacion Barangay Hall", "Poblacion, Baclayon", 100, "Carlos Villanueva"),
            ("Baclayon Central Elementary School", "Poblacion, Baclayon", 300, "Elena Torres"),
            ("Baclayon Municipal Gym", "Poblacion, Baclayon", 500, "Miguel Ramos"),
            ("Poblacion Covered Court", "Purok 2, Poblacion", 180, "Sofia Castro"),
            ("Baclayon Church Convent", "Poblacion, Baclayon", 120, "Ramon Flores"),
            ("Poblacion Health Center", "Purok 5, Poblacion", 60, "Teresa Gonzales"),
            ("Coastal Evacuation Site - Poblacion", "Purok 7, Poblacion (coastal)", 250, "Alberto Rivera"),
        ]
        secretario_cambanac = created_users["secretary_cambanac"]
        secretario_pob = created_users["secretary_poblacion"]
        for name, addr, cap, person in cambanac_centers:
            EvacuationCenter.objects.get_or_create(
                barangay=cambanac, name=name,
                defaults={
                    "address": addr, "capacity": cap, "current_occupancy": random.randint(0, int(cap*0.4)),
                    "status": random.choices(['Active','Active','Active','Under Maintenance'], weights=[8,1,1,1])[0],
                    "contact_person": person, "contact_number": rnd_phone(), "managed_by": secretario_cambanac
                }
            )
        for name, addr, cap, person in poblacion_centers:
            EvacuationCenter.objects.get_or_create(
                barangay=poblacion, name=name,
                defaults={
                    "address": addr, "capacity": cap, "current_occupancy": random.randint(0, int(cap*0.5)),
                    "status": random.choices(['Active','Active','Under Maintenance'], weights=[8,1,1])[0],
                    "contact_person": person, "contact_number": rnd_phone(), "managed_by": secretario_pob
                }
            )
        self.stdout.write(f"Evac centers: {EvacuationCenter.objects.count()}")

        # Hazard Maps (static Project NOAH links)
        noah_base = "https://noah.up.edu.ph"
        hazard_maps = [
            (cambanac, "Cambanac Flood Hazard Map (Project NOAH)", "Flood", f"{noah_base}/know-your-hazards", "Flood susceptibility for Cambanac upland areas, reference from Project NOAH."),
            (cambanac, "Cambanac Landslide Hazard Map", "Landslide", f"{noah_base}/know-your-hazards", "Landslide-prone zones in Cambanac hilly terrain."),
            (cambanac, "Cambanac Earthquake - Ground Shaking Map", "Earthquake", f"{noah_base}/know-your-hazards", "Ground shaking hazard for Cambanac."),
            (cambanac, "Cambanac Storm Surge Reference Advisory", "Storm Surge", f"{noah_base}/know-your-hazards", "General typhoon advisory for inland barangay (lower surge risk)."),
            (poblacion, "Poblacion Flood Hazard Map (Project NOAH)", "Flood", f"{noah_base}/know-your-hazards", "Coastal flood hazard for Poblacion low-lying areas."),
            (poblacion, "Poblacion Storm Surge Hazard Map", "Storm Surge", f"{noah_base}/know-your-hazards", "Storm surge inundation for coastal Poblacion - high risk."),
            (poblacion, "Poblacion Liquefaction Hazard Map", "Earthquake", f"{noah_base}/know-your-hazards", "Liquefaction susceptibility in Poblacion coastal deposits."),
            (poblacion, "Poblacion Landslide Reference (upland fringe)", "Landslide", f"{noah_base}/know-your-hazards", "Low landslide but reference for completeness."),
        ]
        for barangay, title, htype, url, desc in hazard_maps:
            HazardMap.objects.get_or_create(
                barangay=barangay, map_title=title,
                defaults={"hazard_type":htype,"source":"Project NOAH (DOST)","map_url":url,"description":desc,"uploaded_by": secretario_cambanac if barangay==cambanac else secretario_pob}
            )

        # Disasters
        from core.models import Disaster
        Disaster.objects.get_or_create(name="Typhoon Odette Aftermath (Reference)", defaults={"type":"Other","status":"Resolved"})
        Disaster.objects.get_or_create(name="Habagat Flood Watch 2026", defaults={"type":"Flood","status":"Ongoing"})
        Disaster.objects.get_or_create(name="Earthquake Drill 2026", defaults={"type":"Earthquake","status":"Ongoing"})

        # Households - generate synthetic
        # Cambanac: ~50 households for demo (~621 residents would be ~150 HH but we seed 50 for performance)
        # Poblacion: ~70 households (~2106 residents would be ~500 HH but we seed 70)
        # Ensure we have all three priority levels
        def create_households(barangay, puroks, count, household_start, encoded_user):
            for i in range(count):
                n = household_start + i
                head = rnd_name()
                purok = random.choice(puroks)
                addr = f"{random.choice(STREETS)}, {purok}, {barangay.name}"
                phone = rnd_phone() if random.random() < 0.85 else ""  # 15% no number -> siren fallback
                total = random.randint(1,7)
                hh_number = f"{barangay.name[:3].upper()}-{n:04d}"
                hh, created = Household.objects.get_or_create(
                    household_number=hh_number,
                    defaults={
                        "barangay": barangay,
                        "head_of_family": head,
                        "contact_number": phone,
                        "address": addr,
                        "purok": purok,
                        "total_members": total,
                        "encoded_by": encoded_user,
                    }
                )
                if not created:
                    continue
                # Vulnerability indicators with barangay-specific risk bias
                # Cambanac: higher landslide, medium flood
                # Poblacion: higher storm surge, flood, coastal
                if barangay.name == "Cambanac":
                    flood = random.random() < 0.25
                    storm = random.random() < 0.15
                    landslide = random.random() < 0.45
                    coastal = random.random() < 0.05
                    zone = random.choices(["High","Medium","Low"], weights=[0.35,0.4,0.25])[0]
                else:
                    flood = random.random() < 0.5
                    storm = random.random() < 0.55
                    landslide = random.random() < 0.15
                    coastal = random.random() < 0.6
                    zone = random.choices(["High","Medium","Low"], weights=[0.4,0.35,0.25])[0]

                # Ensure some high priority combos: force 25% high, 35% medium, 40% low-ish but via engineered flags
                # For diversity, we explicitly create 3 archetypes periodically
                archetype = i % 10
                if archetype == 0: # Very high vulnerability
                    v_flags = {"has_senior_citizen": True, "has_pwd": random.random()<0.5, "has_pregnant_member": random.random()<0.4, "has_child": True, "has_solo_parent": random.random()<0.3, "house_material":"Salvaged","roof_material":"Cogon","hazard_zone":"High","flood_prone":True,"storm_surge_prone": barangay.name=="Poblacion","landslide_prone": barangay.name=="Cambanac","coastal_zone": barangay.name=="Poblacion"}
                elif archetype == 1: # Medium
                    v_flags = {"has_senior_citizen": random.random()<0.5, "has_pwd": False, "has_pregnant_member": random.random()<0.3, "has_child": random.random()<0.6, "has_solo_parent": False, "house_material":"Mixed","roof_material":"GI Sheet","hazard_zone":"Medium","flood_prone": flood,"storm_surge_prone": storm,"landslide_prone": landslide,"coastal_zone": coastal}
                elif archetype == 2: # Low
                    v_flags = {"has_senior_citizen": False, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False, "house_material":"Concrete","roof_material":"Concrete","hazard_zone":"Low","flood_prone": False,"storm_surge_prone": False,"landslide_prone": False,"coastal_zone": False}
                else:
                    v_flags = {
                        "has_senior_citizen": random.random() < 0.35,
                        "has_pwd": random.random() < 0.18,
                        "has_pregnant_member": random.random() < 0.22,
                        "has_child": random.random() < 0.55,
                        "has_solo_parent": random.random() < 0.2,
                        "house_material": random.choice(HOUSE_MATERIALS),
                        "roof_material": random.choice(ROOF_MATERIALS),
                        "hazard_zone": zone,
                        "flood_prone": flood,
                        "storm_surge_prone": storm,
                        "landslide_prone": landslide,
                        "coastal_zone": coastal,
                    }

                vi = VulnerabilityIndicator.objects.create(
                    household=hh,
                    has_senior_citizen=v_flags["has_senior_citizen"],
                    has_pwd=v_flags["has_pwd"],
                    has_pregnant_member=v_flags["has_pregnant_member"],
                    has_child=v_flags["has_child"],
                    has_solo_parent=v_flags["has_solo_parent"],
                    house_material=v_flags["house_material"],
                    roof_material=v_flags["roof_material"],
                    hazard_zone=v_flags["hazard_zone"],
                    flood_prone=v_flags["flood_prone"],
                    storm_surge_prone=v_flags["storm_surge_prone"],
                    landslide_prone=v_flags["landslide_prone"],
                    coastal_zone=v_flags["coastal_zone"],
                    assessed_by=encoded_user
                )
                # Households members
                # Generate members matching total and vulnerability flags
                members_to_create = []
                # ensure flags consistency: if has_senior true, create one senior
                if v_flags["has_senior_citizen"]:
                    members_to_create.append({"full_name": rnd_name(),"age": random.randint(60,85),"sex":random.choice(["Male","Female"]),"relationship":"Grandparent","is_senior_citizen":True})
                if v_flags["has_pwd"]:
                    members_to_create.append({"full_name": rnd_name(),"age": random.randint(10,50),"sex":random.choice(["Male","Female"]),"relationship":"Member","is_pwd":True})
                if v_flags["has_pregnant_member"]:
                    members_to_create.append({"full_name": rnd_name(),"age": random.randint(20,35),"sex":"Female","relationship":"Member","is_pregnant":True})
                if v_flags["has_child"]:
                    for _ in range(random.randint(1,2)):
                        members_to_create.append({"full_name": rnd_name(),"age": random.randint(1,11),"sex":random.choice(["Male","Female"]),"relationship":"Child","is_child":True})
                # fill remaining to reach total_members
                remaining = total - len(members_to_create)
                if remaining < 0:
                    remaining = 0
                for _ in range(remaining):
                    age = random.randint(12,59)
                    is_senior = age >=60
                    is_child = age <=12
                    members_to_create.append({"full_name": rnd_name(),"age": age,"sex":random.choice(["Male","Female"]),"relationship": random.choice(["Spouse","Member","Child"]),"is_senior_citizen": is_senior,"is_child": is_child})

                # ensure at least head
                if not members_to_create:
                    members_to_create.append({"full_name": head, "age": random.randint(25,55), "sex": random.choice(["Male","Female"]), "relationship": "Head"})
                else:
                    # replace first with head
                    members_to_create[0]["full_name"] = head
                    members_to_create[0]["relationship"] = "Head"

                # trim or pad to total
                members_to_create = members_to_create[:total]
                while len(members_to_create) < total:
                    members_to_create.append({"full_name": rnd_name(),"age": random.randint(13,50),"sex":random.choice(["Male","Female"]),"relationship":"Member"})

                for m in members_to_create:
                    HouseholdMember.objects.create(
                        household=hh,
                        full_name=m["full_name"],
                        age=m["age"],
                        sex=m.get("sex","Male"),
                        relationship=m.get("relationship","Member"),
                        is_senior_citizen=m.get("is_senior_citizen", False),
                        is_pwd=m.get("is_pwd", False),
                        is_pregnant=m.get("is_pregnant", False),
                        is_child=m.get("is_child", False),
                    )

                # Run CART
                label, score = classify_household(vi)
                hh.evacuation_priority = label
                hh.priority_score = score
                hh.save(update_fields=['evacuation_priority','priority_score'])

                # Link resident user to one household for demo (first in each barangay)
                if i==0 and barangay.name=="Cambanac":
                    u = created_users["resident_cambanac"]
                    u.household = hh
                    u.save()
                if i==0 and barangay.name=="Poblacion":
                    u = created_users["resident_poblacion"]
                    u.household = hh
                    u.save()

            self.stdout.write(f"Created {count} households for {barangay.name}")

        create_households(cambanac, PUROKS_CAMBANAC, 50, 1, secretario_cambanac)
        create_households(poblacion, PUROKS_POBLACION, 70, 101, secretario_pob)

        # Announcements
        announcements_data = [
            (cambanac, "Barangay Assembly - Disaster Preparedness", "All residents are invited to the quarterly BDRRM assembly on disaster preparedness. Venue: Cambanac Covered Court.", True, ["Advisory","Informational"], secretario_cambanac),
            (cambanac, "Landslide Advisory: Heavy Rains Expected", "PAGASA forecasts continuous rains. Residents in high hazard zones are advised to stay alert and prepare to evacuate if needed.", True, ["Alert","Advisory"], secretario_cambanac),
            (poblacion, "Coastal Evacuation Drill Schedule", "Municipal evacuation drill for coastal puroks will be held Saturday 8AM. Please cooperate with BDRRMC and Kagawad.", True, ["Advisory","Informational"], secretario_pob),
            (poblacion, "Storm Surge Warning - Typhoon Signal #2", "Storm surge warning for coastal areas. High priority households should prepare for preemptive evacuation.", True, ["Emergency","Alert"], secretario_pob),
            (poblacion, "Barangay Health Mission", "Free health check for senior citizens and PWDs this Friday at Poblacion Health Center.", True, ["Informational"], secretario_pob),
            (None, "Municipal BDRRM Plan 2026 Released", "The Baclayon MDRRMO has released the updated BDRRM plan. Both barangays are covered.", True, ["Informational"], created_users["mdrrmo_officer"]),
        ]
        for barangay, title, body, is_public, cats, posted_by in announcements_data:
            ann, created = Announcement.objects.get_or_create(
                title=title, barangay=barangay,
                defaults={"body": body, "is_public": is_public, "posted_by": posted_by}
            )
            if created:
                for c in cats:
                    AnnouncementCategory.objects.create(announcement=ann, category=c)

        self.stdout.write(self.style.SUCCESS(f"Seeding complete! Households: {Household.objects.count()}, Centers: {EvacuationCenter.objects.count()}, Users: {User.objects.count()}"))
        # print stats
        for b in [cambanac, poblacion]:
            qs = Household.objects.filter(barangay=b, is_archived=False)
            self.stdout.write(f"{b.name}: Total={qs.count()} High={qs.filter(evacuation_priority='High').count()} Medium={qs.filter(evacuation_priority='Medium').count()} Low={qs.filter(evacuation_priority='Low').count()}")
