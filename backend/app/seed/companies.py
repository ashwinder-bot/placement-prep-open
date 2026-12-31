"""Company profiles. Everything here is GENERAL preparation advice, not verified hiring data.

(name, category, official careers URL)
"""

COMPANIES = [
    ("Google", "product", "https://www.google.com/about/careers/applications/"),
    ("Microsoft", "product", "https://careers.microsoft.com/"),
    ("Amazon", "product", "https://www.amazon.jobs/"),
    ("Adobe", "product", "https://www.adobe.com/careers.html"),
    ("Atlassian", "product", "https://www.atlassian.com/company/careers"),
    ("Uber", "product", "https://www.uber.com/us/en/careers/"),
    ("Walmart", "product", "https://careers.walmart.com/"),
    ("Flipkart", "product", "https://www.flipkartcareers.com/"),
    ("PhonePe", "fintech", "https://www.phonepe.com/careers/"),
    ("Paytm", "fintech", "https://paytm.com/careers/"),
    ("Razorpay", "fintech", "https://razorpay.com/jobs/"),
    ("Salesforce", "product", "https://careers.salesforce.com/"),
    ("Oracle", "product", "https://www.oracle.com/careers/"),
    ("IBM", "services", "https://www.ibm.com/careers"),
    ("Accenture", "services", "https://www.accenture.com/in-en/careers"),
    ("TCS", "services", "https://www.tcs.com/careers"),
    ("Infosys", "services", "https://www.infosys.com/careers/"),
    ("Wipro", "services", "https://careers.wipro.com/"),
    ("Cognizant", "services", "https://careers.cognizant.com/"),
    ("Capgemini", "services", "https://www.capgemini.com/careers/"),
    ("Deloitte", "consulting", "https://www.deloitte.com/global/en/careers.html"),
    ("EY", "consulting", "https://www.ey.com/en_in/careers"),
    ("Zoho", "product", "https://www.zoho.com/careers/"),
    ("JPMC", "finance", "https://careers.jpmorgan.com/"),
    ("Goldman Sachs", "finance", "https://www.goldmansachs.com/careers"),
    ("Morgan Stanley", "finance", "https://www.morganstanley.com/careers"),
]

PROFILES = {
    "product": {
        "stages": "Application; online coding assessment; one or more technical interviews; hiring manager or HR round",
        "topics": "DSA; OOP; OS; DBMS; CN; LLD; basic HLD; projects",
        "difficulty": "Medium to Hard", "dsa": "Trees; Graphs; Dynamic Programming; Arrays and Hashing",
        "cs": "OS, DBMS, OOP and CN fundamentals", "design": "LLD often useful; basic HLD helpful", "hr": "Behavioural stories in STAR form; project depth",
    },
    "fintech": {
        "stages": "Application; online assessment; machine coding or technical interviews; hiring manager or HR round",
        "topics": "DSA; LLD; DBMS; SQL; concurrency; projects",
        "difficulty": "Medium to Hard", "dsa": "Arrays and Hashing; Trees; Graphs; Heap and Priority Queue",
        "cs": "DBMS transactions, concurrency, CN", "design": "LLD and machine coding practice recommended", "hr": "Ownership and product thinking",
    },
    "finance": {
        "stages": "Application; online assessment (coding and aptitude); technical interviews; behavioural round",
        "topics": "DSA; OOP; DBMS; SQL; probability and aptitude",
        "difficulty": "Medium", "dsa": "Arrays and Hashing; Dynamic Programming; Trees; Strings",
        "cs": "OOP, DBMS, OS", "design": "Basic design discussion", "hr": "Teamwork, motivation for the domain",
    },
    "services": {
        "stages": "Application; aptitude and coding assessment; technical interview; HR interview",
        "topics": "Aptitude; verbal; pseudocode; OOP; DBMS; SQL; projects",
        "difficulty": "Easy to Medium", "dsa": "Arrays and Hashing; Strings; Sorting, Bit Manipulation and Mathematics",
        "cs": "OOP, DBMS, basic OS and CN", "design": "Rarely central", "hr": "Communication, flexibility, project explanation",
    },
    "consulting": {
        "stages": "Application; aptitude assessment; technical or case discussion; HR interview",
        "topics": "Aptitude; SQL; DBMS; OOP; communication",
        "difficulty": "Easy to Medium", "dsa": "Arrays and Hashing; Strings",
        "cs": "DBMS, SQL, OOP", "design": "Rarely central", "hr": "Communication and structured thinking",
    },
}
