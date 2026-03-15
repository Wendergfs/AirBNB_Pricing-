"""
seed_db.py — Seed database with listings + create default admin user.

Usage:
    python seed_db.py
    python seed_db.py --count 200
    python seed_db.py --clear
    python seed_db.py --admin-email x@x.com --admin-password mypass
"""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.core.database import init_db, SessionLocal, ListingDB
from app.ml.predictor import predictor
from app.auth.models import UserDB, UserRole
from app.auth.utils import hash_password

CITIES = [
    "New York","London","Paris","Amsterdam","Barcelona",
    "Berlin","Tokyo","Sydney","Toronto","Los Angeles",
]
ROOM_TYPES = ["Entire home/apt","Private room","Shared room","Hotel room"]
ROOM_PROBS = [0.60, 0.30, 0.07, 0.03]
PROP_TYPES = ["Apartment","House","Condo","Loft","Studio"]
CURRENCY   = {
    "New York":"USD","Los Angeles":"USD","Toronto":"CAD","London":"GBP",
    "Paris":"EUR","Amsterdam":"EUR","Barcelona":"EUR","Berlin":"EUR",
    "Tokyo":"JPY","Sydney":"AUD",
}
CITY_BASE = {
    "New York":185,"London":160,"Paris":140,"Amsterdam":130,"Barcelona":105,
    "Berlin":95,"Tokyo":110,"Sydney":145,"Toronto":120,"Los Angeles":170,
}
ROOM_MULT = {"Entire home/apt":1.0,"Private room":0.45,"Shared room":0.25,"Hotel room":0.70}
NEIGHBOURHOODS = {
    "New York":["Manhattan","Brooklyn","Queens","Bronx","Staten Island"],
    "London":["Westminster","Camden","Hackney","Shoreditch","Canary Wharf"],
    "Paris":["Marais","Montmartre","Saint-Germain","Bastille","Pigalle"],
    "Amsterdam":["Centrum","Jordaan","De Pijp","Oud-West","Oost"],
    "Barcelona":["Eixample","Gothic Quarter","Gracia","Barceloneta","Sarria"],
    "Berlin":["Mitte","Kreuzberg","Prenzlauer Berg","Friedrichshain","Charlottenburg"],
    "Tokyo":["Shinjuku","Shibuya","Asakusa","Roppongi","Ginza"],
    "Sydney":["CBD","Bondi","Surry Hills","Newtown","Manly"],
    "Toronto":["Downtown","Kensington","Distillery","Yorkville","Annex"],
    "Los Angeles":["Hollywood","Venice","Santa Monica","Silver Lake","Downtown"],
}
CITY_CENTRES = {
    "New York":(40.71,-74.01),"London":(51.51,-0.13),"Paris":(48.86,2.35),
    "Amsterdam":(52.37,4.90),"Barcelona":(41.38,2.17),"Berlin":(52.52,13.40),
    "Tokyo":(35.68,139.69),"Sydney":(-33.87,151.21),"Toronto":(43.65,-79.38),
    "Los Angeles":(34.05,-118.24),
}


def gen_listing(rng, city):
    rt  = rng.choices(ROOM_TYPES, weights=ROOM_PROBS)[0]
    bed = rng.choices([0,1,2,3,4,5], weights=[0.08,0.35,0.30,0.15,0.08,0.04])[0]
    bat = max(0.5, bed * rng.uniform(0.5, 1.2))
    acc = max(1, min(16, bed * 2 + rng.randint(0, 2)))
    rev = round(rng.uniform(3.0, 5.0), 1)
    avail = rng.randint(30, 365)
    nb = rng.choice(NEIGHBOURHOODS[city])
    clat, clon = CITY_CENTRES[city]
    lat = clat + rng.uniform(-0.08, 0.08)
    lon = clon + rng.uniform(-0.08, 0.08)
    base  = CITY_BASE[city]
    mult  = ROOM_MULT[rt]
    price = round(max(10, min(2000,
        base * mult * (1+max(bed-1,0)*0.22) *
        (1+((rev-3)/2)*0.15) * rng.uniform(0.85,1.15)
    )), 2)
    return {
        "city":city,"neighbourhood":nb,"room_type":rt,
        "property_type":rng.choice(PROP_TYPES),
        "bedrooms":float(bed),"bathrooms":round(bat,1),
        "accommodates":acc,"latitude":round(lat,5),"longitude":round(lon,5),
        "review_score":rev,"number_of_reviews":rng.randint(0,300),
        "availability_365":avail,"actual_price":price,"currency":CURRENCY[city],
    }


def create_admin(db, email, password, username="admin"):
    existing = db.query(UserDB).filter(UserDB.email == email).first()
    if existing:
        if existing.role != UserRole.admin:
            existing.role = UserRole.admin
            db.commit()
            print(f"  ℹ️  Upgraded {email} to admin")
        else:
            print(f"  ℹ️  Admin {email} already exists — skipping")
        return existing

    admin = UserDB(
        email=email,
        username=username,
        hashed_password=hash_password(password),
        full_name="Platform Admin",
        role=UserRole.admin,
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    print(f"  ✅ Admin created: {email}  (password: {password})")
    return admin


def seed(count=500, clear=False, seed_val=42,
         admin_email="admin@airbnb-pricing.com", admin_password="Admin123!"):

    init_db()
    db = SessionLocal()

    try:
        if clear:
            deleted = db.query(ListingDB).delete()
            db.commit()
            print(f"🗑️  Cleared {deleted} listings")

        print("\n👤 Admin user:")
        create_admin(db, admin_email, admin_password)

        print(f"\n📋 Seeding {count} listings…")
        rng = random.Random(seed_val)
        cities = CITIES * (count // len(CITIES) + 1)
        rng.shuffle(cities)
        cities = cities[:count]

        for i, city in enumerate(cities):
            data = gen_listing(rng, city)
            pred = predictor.predict(data)
            db.add(ListingDB(**data, predicted_price=round(pred["predicted_price_usd"], 2)))
            if (i + 1) % 100 == 0:
                db.commit()
                print(f"  … {i+1}/{count}")

        db.commit()
        total        = db.query(ListingDB).count()
        total_users  = db.query(UserDB).count()

        print(f"\n✅ Done!")
        print(f"   Listings in DB : {total}")
        print(f"   Users in DB    : {total_users}")
        print(f"\n🔑 Login credentials:")
        print(f"   Email    : {admin_email}")
        print(f"   Password : {admin_password}")
        print(f"\n💡 Register as admin from the app:")
        print(f"   Use admin code : ADMIN2024")

    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--count",          type=int,  default=500)
    p.add_argument("--clear",          action="store_true")
    p.add_argument("--seed",           type=int,  default=42)
    p.add_argument("--admin-email",    default="admin@airbnb-pricing.com")
    p.add_argument("--admin-password", default="Admin123!")
    args = p.parse_args()
    seed(count=args.count, clear=args.clear, seed_val=args.seed,
         admin_email=args.admin_email, admin_password=args.admin_password)
