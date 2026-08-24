import random
from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import AddOn
from apps.core.models import Offer
from apps.destinations.models import Destination
from apps.flights.models import Aircraft, Airline, Airport, Fare, Flight, Seat

AIRPORTS = [
    ("LHE", "Allama Iqbal International Airport", "Lahore", "Pakistan", "Asia/Karachi"),
    ("ISB", "Islamabad International Airport", "Islamabad", "Pakistan", "Asia/Karachi"),
    ("KHI", "Jinnah International Airport", "Karachi", "Pakistan", "Asia/Karachi"),
    ("DXB", "Dubai International Airport", "Dubai", "United Arab Emirates", "Asia/Dubai"),
    ("DOH", "Hamad International Airport", "Doha", "Qatar", "Asia/Qatar"),
    ("IST", "Istanbul Airport", "Istanbul", "Turkiye", "Europe/Istanbul"),
    ("LHR", "London Heathrow Airport", "London", "United Kingdom", "Europe/London"),
    ("JFK", "John F. Kennedy International Airport", "New York", "United States", "America/New_York"),
    ("CDG", "Paris Charles de Gaulle Airport", "Paris", "France", "Europe/Paris"),
    ("NRT", "Narita International Airport", "Tokyo", "Japan", "Asia/Tokyo"),
    ("SIN", "Singapore Changi Airport", "Singapore", "Singapore", "Asia/Singapore"),
    ("KUL", "Kuala Lumpur International Airport", "Kuala Lumpur", "Malaysia", "Asia/Kuala_Lumpur"),
    ("MLE", "Velana International Airport", "Male", "Maldives", "Indian/Maldives"),
]

AIRCRAFT = [
    dict(
        name="AEROVA A320", manufacturer="Airbus", model_code="A320-200", range_km=6100,
        cruising_speed_kmh=828, total_passengers=150, business_seats=12, economy_seats=138,
        seat_layout="3-3", image_url="https://images.unsplash.com/photo-1583500178690-f7fd8cf7a7c9?w=1200&q=80",
        features=["Wi-Fi", "In-seat power", "Overhead entertainment", "Extra legroom exit rows"],
    ),
    dict(
        name="AEROVA A330", manufacturer="Airbus", model_code="A330-300", range_km=11750,
        cruising_speed_kmh=871, total_passengers=277, business_seats=30, premium_economy_seats=21, economy_seats=226,
        seat_layout="2-4-2", image_url="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1200&q=80",
        features=["Lie-flat business seats", "Wi-Fi", "Personal entertainment screens", "Mood lighting"],
    ),
    dict(
        name="AEROVA A350", manufacturer="Airbus", model_code="A350-900", range_km=15000,
        cruising_speed_kmh=903, first_seats=8, total_passengers=325, business_seats=36, premium_economy_seats=28, economy_seats=253,
        seat_layout="3-3-3", image_url="https://images.unsplash.com/photo-1517400508447-f8dd518b86db?w=1200&q=80",
        features=["First class suites", "Lie-flat business seats", "Quiet cabin", "High-speed Wi-Fi"],
    ),
    dict(
        name="AEROVA 787", manufacturer="Boeing", model_code="787-9 Dreamliner", range_km=14140,
        cruising_speed_kmh=903, total_passengers=290, business_seats=28, premium_economy_seats=24, economy_seats=238,
        seat_layout="3-3-3", image_url="https://images.unsplash.com/photo-1583373834259-46cc92173cb7?w=1200&q=80",
        features=["Larger windows", "Lower cabin altitude", "Lie-flat business seats", "Wi-Fi"],
    ),
]

# (origin, destination, aircraft_name, duration_hours, economy_base_price_pkr)
ROUTES = [
    ("LHE", "DXB", "AEROVA A320", 4.0, 68000),
    ("DXB", "LHE", "AEROVA A320", 3.7, 68000),
    ("ISB", "DXB", "AEROVA A320", 3.8, 71000),
    ("DXB", "ISB", "AEROVA A320", 3.6, 71000),
    ("KHI", "DXB", "AEROVA A320", 2.0, 54999),
    ("DXB", "KHI", "AEROVA A320", 2.1, 54999),
    ("LHE", "IST", "AEROVA A330", 6.5, 92000),
    ("IST", "LHE", "AEROVA A330", 6.8, 92000),
    ("ISB", "IST", "AEROVA A330", 6.2, 89999),
    ("IST", "ISB", "AEROVA A330", 6.4, 89999),
    ("KHI", "LHR", "AEROVA A350", 8.5, 149999),
    ("LHR", "KHI", "AEROVA A350", 9.0, 149999),
    ("LHE", "LHR", "AEROVA A350", 8.8, 154999),
    ("LHR", "LHE", "AEROVA A350", 9.2, 154999),
    ("ISB", "CDG", "AEROVA A330", 8.0, 159000),
    ("CDG", "ISB", "AEROVA A330", 8.3, 159000),
    ("KHI", "JFK", "AEROVA 787", 15.5, 289999),
    ("JFK", "KHI", "AEROVA 787", 16.0, 289999),
    ("DXB", "JFK", "AEROVA 787", 13.5, 245000),
    ("JFK", "DXB", "AEROVA 787", 13.8, 245000),
    ("KHI", "SIN", "AEROVA A330", 6.9, 132000),
    ("SIN", "KHI", "AEROVA A330", 7.1, 132000),
    ("LHE", "KUL", "AEROVA A330", 6.3, 118000),
    ("KUL", "LHE", "AEROVA A330", 6.6, 118000),
    ("KHI", "MLE", "AEROVA A320", 4.2, 98000),
    ("MLE", "KHI", "AEROVA A320", 4.0, 98000),
    ("DXB", "NRT", "AEROVA 787", 9.8, 178000),
    ("NRT", "DXB", "AEROVA 787", 10.2, 178000),
    ("ISB", "DOH", "AEROVA A320", 3.2, 62000),
    ("DOH", "ISB", "AEROVA A320", 3.0, 62000),
]

FARE_MULTIPLIERS = {
    "economy": 1.0,
    "premium_economy": 1.6,
    "business": 2.8,
    "first": 4.5,
}

DESTINATIONS = [
    dict(
        code="DXB", name="Dubai", tagline="Where the future meets the horizon.",
        description=(
            "A city of soaring towers and golden dunes, Dubai blends futuristic architecture with "
            "centuries-old souks and desert adventure. From the world's tallest building to tranquil "
            "beach mornings, Dubai moves at its own dazzling pace."
        ),
        hero="https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1518684079-3c830dcef090?w=1200&q=80",
            "https://images.unsplash.com/photo-1580674285054-bed31e145f59?w=1200&q=80",
        ],
        best_time="November to March", price=54999,
        attractions=["Burj Khalifa", "Dubai Marina", "Desert Safari", "Gold Souk"],
    ),
    dict(
        code="IST", name="Istanbul", tagline="Two continents, one unforgettable skyline.",
        description=(
            "Istanbul straddles Europe and Asia across the shimmering Bosphorus, layering Ottoman "
            "palaces, Byzantine domes, and buzzing bazaars into one endlessly walkable city."
        ),
        hero="https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1541432901042-2d8bd64b4a9b?w=1200&q=80",
            "https://images.unsplash.com/photo-1527838832700-5059252407fa?w=1200&q=80",
        ],
        best_time="April to June, September to November", price=89999,
        attractions=["Hagia Sophia", "Grand Bazaar", "Bosphorus Cruise", "Topkapi Palace"],
    ),
    dict(
        code="LHR", name="London", tagline="Timeless streets, modern pulse.",
        description=(
            "From red buses gliding past centuries-old landmarks to riverside galleries and world-class "
            "theatre, London rewards travelers who love history with a contemporary edge."
        ),
        hero="https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1543832923-44667a44c804?w=1200&q=80",
            "https://images.unsplash.com/photo-1520986606214-8b456906c813?w=1200&q=80",
        ],
        best_time="May to September", price=149999,
        attractions=["Tower Bridge", "The British Museum", "West End Theatre", "Camden Market"],
    ),
    dict(
        code="CDG", name="Paris", tagline="Every avenue leads to something beautiful.",
        description=(
            "Paris pairs iconic monuments with quiet cobbled lanes, riverside bookstalls, and some of "
            "the world's finest cuisine — a city built for slow mornings and golden-hour walks."
        ),
        hero="https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1431274172761-fca41d930114?w=1200&q=80",
            "https://images.unsplash.com/photo-1499856871958-5b9627545d1a?w=1200&q=80",
        ],
        best_time="June to August, December", price=159000,
        attractions=["Eiffel Tower", "Louvre Museum", "Montmartre", "Seine River Cruise"],
    ),
    dict(
        code="MLE", name="Maldives", tagline="Where the ocean becomes a mirror for the sky.",
        description=(
            "Overwater villas, coral gardens, and horizon-to-horizon turquoise — the Maldives is "
            "an archipelago built entirely for slowing down and looking outward."
        ),
        hero="https://images.unsplash.com/photo-1573843981267-be1999ff37cd?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=1200&q=80",
            "https://images.unsplash.com/photo-1573843981267-be1999ff37cd?w=1200&q=80",
        ],
        best_time="November to April", price=98000,
        attractions=["Overwater Bungalows", "Coral Reef Snorkeling", "Sandbank Picnics", "Sunset Cruises"],
    ),
    dict(
        code="JFK", name="New York", tagline="The city that writes its own skyline.",
        description=(
            "New York never settles — Broadway marquees, Central Park mornings, and a skyline "
            "that reinvents itself in every borough. Come for a weekend, stay obsessed."
        ),
        hero="https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1522083165195-3424ed129620?w=1200&q=80",
            "https://images.unsplash.com/photo-1485871981521-5b1fd3805eee?w=1200&q=80",
        ],
        best_time="April to June, September to November", price=289999,
        attractions=["Central Park", "Times Square", "The Met", "Brooklyn Bridge"],
    ),
    dict(
        code="NRT", name="Tokyo", tagline="Ancient temples, neon horizons.",
        description=(
            "Tokyo layers centuries-old shrines beneath a skyline of neon and glass, where quiet "
            "gardens sit minutes from the busiest crossings on Earth."
        ),
        hero="https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1503899036084-c55cdd92da26?w=1200&q=80",
            "https://images.unsplash.com/photo-1493780474015-ba834fd0ce2f?w=1200&q=80",
        ],
        best_time="March to May, October to November", price=178000,
        attractions=["Shibuya Crossing", "Senso-ji Temple", "Tokyo Tower", "Tsukiji Outer Market"],
    ),
    dict(
        code="SIN", name="Singapore", tagline="A garden city built for tomorrow.",
        description=(
            "Singapore fuses rainforest and skyline — hawker-stall feasts, cloud-forest domes, "
            "and some of the most striking modern architecture in Asia, all a short walk apart."
        ),
        hero="https://images.unsplash.com/photo-1525625293386-3f8f99389edd?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1565967511849-76a60a516170?w=1200&q=80",
            "https://images.unsplash.com/photo-1496939376851-89342e90adcd?w=1200&q=80",
        ],
        best_time="February to April", price=132000,
        attractions=["Gardens by the Bay", "Marina Bay Sands", "Sentosa Island", "Hawker Centres"],
    ),
    dict(
        code="KUL", name="Kuala Lumpur", tagline="Twin towers, endless flavour.",
        description=(
            "Kuala Lumpur mixes soaring towers with street-food alleys and rainforest day trips, "
            "a warm, walkable capital that rewards curious travelers."
        ),
        hero="https://images.unsplash.com/photo-1596422846543-75c6fc197f07?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1596422846543-75c6fc197f07?w=1200&q=80",
            "https://images.unsplash.com/photo-1591456983933-0e58ce38aef8?w=1200&q=80",
        ],
        best_time="December to February", price=118000,
        attractions=["Petronas Towers", "Batu Caves", "Bukit Bintang", "Central Market"],
    ),
    dict(
        code="DOH", name="Doha", tagline="Desert heritage, world-class ambition.",
        description=(
            "Doha's shimmering Corniche gives way to museum-quality architecture and traditional "
            "dhow harbours — a compact capital moving quickly into the future."
        ),
        hero="https://images.unsplash.com/photo-1539768942893-daf53e448371?w=1600&q=80",
        gallery=[
            "https://images.unsplash.com/photo-1544365558-35aa4afcf11f?w=1200&q=80",
            "https://images.unsplash.com/photo-1518684079-3c830dcef090?w=1200&q=80",
        ],
        best_time="November to March", price=62000,
        attractions=["Museum of Islamic Art", "Souq Waqif", "The Pearl", "Katara Cultural Village"],
    ),
]

ADDONS = [
    dict(category="baggage", name="Extra 10kg Baggage", description="Add 10kg to your checked baggage allowance.",
         icon="fa-suitcase-rolling", price=3500,
         image_url="https://images.unsplash.com/photo-1553531384-cc64ac80f931?w=800&q=80"),
    dict(category="baggage", name="Extra 20kg Baggage", description="Add 20kg to your checked baggage allowance.",
         icon="fa-suitcase", price=6000,
         image_url="https://images.unsplash.com/photo-1553531384-cc64ac80f931?w=800&q=80"),
    dict(category="seat_upgrade", name="Extra Legroom Seat", description="Upgrade to a seat with extra legroom.",
         icon="fa-chair", price=4500,
         image_url="https://images.unsplash.com/photo-1540339832862-474599807836?w=800&q=80"),
    dict(category="meal", name="Signature In-Flight Meal", description="A chef-curated meal served at altitude.",
         icon="fa-utensils", price=2200,
         image_url="https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=800&q=80"),
    dict(category="lounge", name="Premium Lounge Access", description="Relax pre-flight in the AEROVA lounge.",
         icon="fa-couch", price=8500,
         image_url="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=800&q=80"),
    dict(category="insurance", name="Travel Insurance", description="Coverage for delays, cancellations, and medical needs.",
         icon="fa-shield-halved", price=1800,
         image_url="https://images.unsplash.com/photo-1450101499163-c8848c66ca85?w=800&q=80"),
    dict(category="priority_boarding", name="Priority Boarding", description="Board first and settle in without the rush.",
         icon="fa-bolt", price=1500,
         image_url="https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=800&q=80"),
    dict(category="wifi", name="In-Flight Wi-Fi Pass", description="Stay connected for the entire flight.",
         icon="fa-wifi", price=2000,
         image_url="https://images.unsplash.com/photo-1520869309377-eda0f6b70376?w=800&q=80"),
]

OFFERS = [
    ("KHI", "DXB", 54999),
    ("ISB", "IST", 89999),
    ("KHI", "LHR", 149999),
]


def economy_columns_for_layout(layout):
    """'3-3' -> ['A','B','C','D','E','F']; '2-4-2' -> ['A','B','C','D','E','F','G','H']."""
    letters = "ABCDEFGHJK"
    groups = [int(n) for n in layout.split("-")]
    total = sum(groups)
    return list(letters[:total])


class Command(BaseCommand):
    help = "Populate the database with realistic AEROVA demo data (airports, flights, destinations, offers, add-ons)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=14, help="Number of future days to generate flights for.")
        parser.add_argument("--flush", action="store_true", help="Delete existing seeded data first.")

    @transaction.atomic
    def handle(self, *args, **options):
        days = options["days"]

        self.stdout.write("Seeding airports...")
        airports = {}
        for code, name, city, country, tz in AIRPORTS:
            airport, _ = Airport.objects.update_or_create(
                code=code, defaults={"name": name, "city": city, "country": country, "timezone": tz}
            )
            airports[code] = airport

        self.stdout.write("Seeding airline...")
        airline, _ = Airline.objects.update_or_create(code="AV", defaults={"name": "AEROVA"})

        self.stdout.write("Seeding aircraft...")
        aircraft_map = {}
        for spec in AIRCRAFT:
            spec = dict(spec)
            name = spec.pop("name")
            aircraft, _ = Aircraft.objects.update_or_create(name=name, defaults=spec)
            aircraft_map[name] = aircraft

        self.stdout.write(f"Seeding flights for the next {days} days...")
        Flight.objects.filter(airline=airline).delete()  # safe to regenerate schedule each run
        rng = random.Random(42)
        flight_counter = 1000
        today = timezone.localdate()

        for day_offset in range(days):
            flight_date = today + timedelta(days=day_offset)
            for origin_code, dest_code, aircraft_name, duration_hours, base_price in ROUTES:
                if rng.random() < 0.15:
                    continue  # a little schedule variance, not every route flies every day
                departure_hour = rng.choice([6, 9, 11, 14, 17, 20, 23])
                departure_minute = rng.choice([0, 15, 30, 45])
                departure_dt = timezone.make_aware(
                    datetime.combine(flight_date, datetime.min.time())
                    + timedelta(hours=departure_hour, minutes=departure_minute)
                )
                arrival_dt = departure_dt + timedelta(hours=duration_hours)

                flight_counter += 1
                flight = Flight.objects.create(
                    airline=airline,
                    flight_number=f"AV{flight_counter}",
                    aircraft=aircraft_map[aircraft_name],
                    origin=airports[origin_code],
                    destination=airports[dest_code],
                    departure_time=departure_dt,
                    arrival_time=arrival_dt,
                    stops=0,
                    gate=f"{rng.choice('ABCD')}{rng.randint(1, 24)}",
                    terminal=str(rng.choice([1, 2, 3])),
                    is_active=True,
                )

                aircraft = aircraft_map[aircraft_name]
                price_wobble = rng.uniform(0.92, 1.12)
                cabin_seat_counts = {
                    "economy": aircraft.economy_seats,
                    "premium_economy": aircraft.premium_economy_seats,
                    "business": aircraft.business_seats,
                    "first": aircraft.first_seats,
                }
                for cabin_class, multiplier in FARE_MULTIPLIERS.items():
                    seat_count = cabin_seat_counts.get(cabin_class, 0)
                    if seat_count <= 0:
                        continue
                    price = round(base_price * multiplier * price_wobble, -2)
                    Fare.objects.create(
                        flight=flight,
                        cabin_class=cabin_class,
                        price=price,
                        seats_available=seat_count,
                        baggage_allowance_kg={"economy": 20, "premium_economy": 30, "business": 40, "first": 50}[cabin_class],
                        cabin_baggage_kg=7 if cabin_class == "economy" else 10,
                        is_refundable=cabin_class in ("business", "first"),
                        meal_included=cabin_class != "economy" or rng.random() > 0.3,
                        wifi_available=True,
                    )

                self._generate_seats(flight, aircraft, rng)

        self.stdout.write("Seeding destinations...")
        for order, dest in enumerate(DESTINATIONS):
            airport = airports[dest["code"]]
            Destination.objects.update_or_create(
                airport=airport,
                defaults=dict(
                    name=dest["name"],
                    slug=dest["name"].lower().replace(" ", "-"),
                    tagline=dest["tagline"],
                    description=dest["description"],
                    hero_image_url=dest["hero"],
                    gallery_image_urls=dest["gallery"],
                    best_time_to_visit=dest["best_time"],
                    popular_attractions=dest["attractions"],
                    starting_price=dest["price"],
                    is_featured=True,
                    order=order,
                ),
            )

        self.stdout.write("Seeding special offers...")
        Offer.objects.all().delete()
        for order, (origin_code, dest_code, price) in enumerate(OFFERS):
            origin = airports[origin_code]
            destination = airports[dest_code]
            Offer.objects.create(
                title=f"{origin.city} to {destination.city}",
                origin=origin,
                destination=destination,
                starting_price=price,
                image_url=next((d["hero"] for d in DESTINATIONS if d["code"] == dest_code), ""),
                valid_until=today + timedelta(days=60),
                is_active=True,
                order=order,
            )

        self.stdout.write("Seeding add-on catalog...")
        for addon in ADDONS:
            AddOn.objects.update_or_create(name=addon["name"], defaults=addon)

        self.stdout.write("Creating demo account...")
        demo_user, created = User.objects.get_or_create(
            username="demo.traveler",
            defaults={"email": "demo.traveler@aerova.example", "first_name": "Amina", "last_name": "Khan"},
        )
        if created:
            demo_user.set_password("AerovaDemo123!")
            demo_user.save()

        total_flights = Flight.objects.filter(airline=airline).count()
        self.stdout.write(self.style.SUCCESS(
            f"\nDone. Seeded {len(airports)} airports, {len(aircraft_map)} aircraft types, "
            f"{total_flights} flights, {len(DESTINATIONS)} destinations, {len(OFFERS)} offers, {len(ADDONS)} add-ons.\n"
            f"Demo login -> username: demo.traveler / password: AerovaDemo123! (dev/demo only — change or remove in production)."
        ))

    def _generate_seats(self, flight, aircraft, rng):
        seats_to_create = []

        def add_cabin(cabin_class, seat_count, layout, row_start, seat_type_fn):
            if seat_count <= 0:
                return row_start
            columns = economy_columns_for_layout(layout)
            per_row = len(columns)
            rows_needed = (seat_count + per_row - 1) // per_row
            created = 0
            row = row_start
            while created < seat_count:
                for col in columns:
                    if created >= seat_count:
                        break
                    seat_type, extra = seat_type_fn(row, col, row_start, rows_needed)
                    seats_to_create.append(
                        Seat(
                            flight=flight,
                            seat_number=f"{row}{col}",
                            row=row,
                            column=col,
                            cabin_class=cabin_class,
                            seat_type=seat_type,
                            extra_price=extra,
                        )
                    )
                    created += 1
                row += 1
            return row

        def first_type(row, col, row_start, rows_needed):
            return "premium", 15000

        def business_type(row, col, row_start, rows_needed):
            return "premium", 8000

        def premium_economy_type(row, col, row_start, rows_needed):
            return "premium", 3500

        def economy_type(row, col, row_start, rows_needed):
            if row == row_start:
                return "exit_row", 2500
            if row == row_start + rows_needed - 1:
                return "exit_row", 2500
            if rng.random() < 0.08:
                return "premium", 1500
            return "standard", 0

        next_row = 1
        next_row = add_cabin("first", aircraft.first_seats, "1-1" if aircraft.first_seats <= 8 else "2-2", next_row, first_type)
        next_row = add_cabin("business", aircraft.business_seats, "2-2", next_row, business_type)
        next_row = add_cabin("premium_economy", aircraft.premium_economy_seats, "2-3-2" if aircraft.premium_economy_seats > 30 else "2-2", next_row, premium_economy_type)
        add_cabin("economy", aircraft.economy_seats, aircraft.seat_layout, next_row, economy_type)

        Seat.objects.bulk_create(seats_to_create, batch_size=500)
