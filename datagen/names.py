"""Name and place lists. All organisation names are invented."""

MALE_FIRST = ["Arjun", "Rahul", "Karthik", "Vikram", "Suresh", "Ramesh", "Anil", "Rajesh",
              "Sanjay", "Arun", "Prakash", "Vijay", "Naveen", "Deepak", "Ganesh", "Imran",
              "Joseph", "Gurpreet", "Siddharth", "Balaji"]
FEMALE_FIRST = ["Priya", "Anjali", "Divya", "Lakshmi", "Kavya", "Sneha", "Pooja", "Meena",
                "Revathi", "Swathi", "Nandini", "Shalini", "Keerthana", "Radha", "Neha",
                "Fatima", "Mary", "Harini", "Pavithra", "Simran"]
SURNAMES = ["Sharma", "Iyer", "Reddy", "Nair", "Patel", "Gupta", "Kumar", "Singh", "Rao",
            "Menon", "Pillai", "Das", "Banerjee", "Joshi", "Kulkarni", "Naidu", "Shetty",
            "Khan", "Fernandes", "Krishnan"]
CITIES = ["Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Pune", "Delhi", "Kolkata",
          "Ahmedabad", "Jaipur", "Lucknow", "Kochi", "Coimbatore", "Indore", "Madurai"]
STREETS = ["Nehru Street", "Gandhi Road", "Main Road", "Temple Street", "Station Road",
           "Lake View Road", "Market Road", "Church Street", "College Road"]
EMAIL_DOMAINS = ["gmail.com", "yahoo.co.in", "outlook.com", "rediffmail.com"]

SHOP_PREFIXES = ["Sri Balaji", "Annapoorna", "Green Leaf", "Royal", "New Star", "Lakshmi",
                 "Ganesh", "Sunrise", "Kaveri", "Om Sai"]

# (name, category). Billers have category "utility".
MERCHANTS = [
    ("Green Basket Grocery", "grocery"), ("Daily Needs Mart", "grocery"),
    ("Spice Route Kitchen", "restaurant"), ("Biryani House", "restaurant"),
    ("Dakshin Fuel Station", "fuel"), ("Raga Pharmacy", "pharmacy"),
    ("Sitara Electronics", "electronics"), ("Trendz Fashion", "clothing"),
    ("Metro Cinemas", "entertainment"), ("Safar Travels", "travel"),
    ("Comfort Stay Hotels", "travel"),
    ("Urja Power Distribution", "utility"), ("Jalam Water Board", "utility"),
    ("Nimbus Broadband", "utility"), ("Vega Mobile", "utility"),
]

EMPLOYERS = ["Kaveri Infotech Pvt Ltd", "Brahmaputra Logistics Ltd", "Sahyadri Textiles Ltd",
             "Nilgiri Healthcare Pvt Ltd", "Vindhya Engineering Works", "Ganga Foods Pvt Ltd",
             "Aravalli Software Labs", "Konkan Shipping Co", "Deccan Pharma Labs",
             "Thar Solar Energy", "Malabar Exports Ltd", "Godavari Constructions"]

SMALL_BUSINESS_TYPES = [("kirana", "Kirana Store"), ("pharmacy", "Medicals"),
                        ("restaurant", "Restaurant"), ("hardware", "Hardware"),
                        ("bakery", "Bakery"), ("salon", "Salon")]
SUPPLIER_SUFFIXES = ["Wholesale Traders", "Distributors", "Agencies", "Enterprises"]

# Invented external counterparties used by fraud schemes (used in Step 4).
SHELL_COMPANIES = ["Nova Global Trading FZE", "Apex Impex Ltd", "Silverline Commodities",
                   "Orbit Ventures LLP", "Bluewave Exim", "Polaris Tradelinks"]
EXIT_POINTS = ["EXT:INTL_REMITTANCE", "EXT:CoinVault Exchange", "EXT:Prepaid Wallet Load"]
NBFCS = ["EXT:Sahay Credit NBFC", "EXT:Kosh Finance", "EXT:InstaRupee Lending"]