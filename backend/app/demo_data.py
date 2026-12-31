"""The demo content for `python -m app.seed_demo`. Only data, no logic.

People are named by the first part of their email: "ben" is ben@example.com.
Every date is a number of days: "ago" is before today, "due" is after today,
so a due of -3 is three days overdue.
"""

from app.schemas.employee import EmployeeCreate

NEW_EMPLOYEES = [
    EmployeeCreate(name="Daniel Okafor", email="daniel@example.com", password="EmployeePass123!", department="Infrastructure", designation="Infrastructure Engineer"),
    EmployeeCreate(name="Sofia Martinez", email="sofia@example.com", password="EmployeePass123!", department="Quality Assurance", designation="QA Engineer"),
    EmployeeCreate(name="Priya Nair", email="priya@example.com", password="EmployeePass123!", department="Data", designation="Data Analyst"),
    EmployeeCreate(name="Liam Walsh", email="liam@example.com", password="EmployeePass123!", department="Finance", designation="Financial Analyst"),
    EmployeeCreate(name="Hannah Klein", email="hannah@example.com", password="EmployeePass123!", department="Human Resources", designation="HR Manager"),
]

# Each task: title, assignee, status, priority, created days ago, due in days.
# No due date is yesterday, today or 3-4 days away, so a different time zone
# never moves a task between overdue, due soon and later.
PROJECTS = [
    {
        "name": "Annual report", "created": 150, "archived": 40,
        "description": "Yearly results for customers and partners, in print and online.",
        "tasks": [
            ("Collect department figures", "liam", "Completed", "High", 145, -90),
            ("Design report layout", "asha", "Completed", "Medium", 140, -80),
            ("Review final draft", "chloe", "Completed", "High", 130, -42),
        ],
    },
    {
        "name": "Email platform switch", "created": 120, "archived": 25,
        "description": "Move the whole company to the new email provider.",
        "tasks": [
            ("Choose email provider", "daniel", "Completed", "High", 115, -70),
            ("Move all mailboxes", "daniel", "Completed", "High", 100, -30),
            ("Train staff on the new email", "hannah", "Completed", "Low", 90, -28),
        ],
    },
    {
        "name": "Website redesign", "created": 60,
        "description": "A faster, clearer website that also works well on phones.",
        "tasks": [
            ("Review current pages", "chloe", "Completed", "Medium", 58, -40),
            ("Create homepage wireframes", "asha", "Completed", "High", 54, -32),
            ("Build shared header and footer", "ben", "Completed", "Medium", 48, -18),
            ("Write new product page text", "maya", "Completed", "Medium", 42, -12),
            ("Set up analytics events", "ben", "Completed", "Low", 36, -10),
            ("Compress homepage images", "ben", "Completed", "Low", 30, -7),
            ("Build responsive pricing page", "ben", "Review", "High", 21, 2),
            ("Connect contact form to the API", "ravi", "In Progress", "High", 18, -3),
            ("Check colour contrast on all pages", "asha", "In Progress", "Medium", 14, 2),
            ("Test checkout on mobile browsers", "sofia", "Todo", "High", 9, 2),
        ],
    },
    {
        "name": "Cloud migration", "created": 50,
        "description": "Move our servers and backups from the office to the cloud.",
        "tasks": [
            ("List all servers and owners", "daniel", "Completed", "High", 48, -30),
            ("Compare hosting costs", "liam", "Completed", "Medium", 44, -20),
            ("Move staging database", "daniel", "In Progress", "High", 20, 2),
            ("Set up nightly backups", "daniel", "Review", "High", 16, 5),
            ("Approve yearly hosting budget", "liam", "In Progress", "Medium", 15, -3),
            ("Move file storage", "ravi", "Todo", "Medium", 12, 20),
            ("Update API connection settings", "ravi", "Todo", "Low", 10, 22),
        ],
    },
    {
        "name": "Mobile app launch", "created": 45,
        "description": "The first version of our app for Android and iPhone.",
        "tasks": [
            ("Define launch features", "chloe", "Completed", "High", 44, -28),
            ("Design onboarding screens", "asha", "Completed", "High", 38, -20),
            ("Set up app build pipeline", "ravi", "Completed", "Medium", 34, -14),
            ("Build login screen", "ben", "Review", "High", 22, -2),
            ("Build task list screen", "ben", "In Progress", "High", 17, 1),
            ("Write regression test plan", "sofia", "In Progress", "Medium", 13, 2),
            ("Add push notifications", "ravi", "In Progress", "Medium", 12, 6),
            ("Design app store screenshots", "asha", "Todo", "Low", 10, 9),
            ("Add offline mode", "ben", "Todo", "Medium", 8, 14),
        ],
    },
    {
        "name": "Customer support portal", "created": 35,
        "description": "One place where customers can ask for help and follow the answer.",
        "tasks": [
            ("Interview support agents", "chloe", "Completed", "High", 33, -20),
            ("Create ticket database", "ravi", "Completed", "High", 30, -12),
            ("Build ticket list page", "ben", "In Progress", "High", 19, -4),
            ("Import old tickets", "ravi", "In Progress", "Medium", 16, -2),
            ("Design ticket detail page", "asha", "Review", "High", 13, 1),
            ("Add ticket search", "ravi", "Todo", "Medium", 9, 8),
            ("Build reply editor", "ben", "Todo", "Medium", 8, 12),
            ("Measure average reply time", "priya", "Todo", "Low", 7, 15),
        ],
    },
    {
        "name": "Employee onboarding", "created": 25,
        "description": "Give every new colleague a clear and friendly first month.",
        "tasks": [
            ("Write welcome guide", "hannah", "Completed", "High", 24, -9),
            ("Plan first week schedule", "hannah", "In Progress", "High", 12, 1),
            ("Record product introduction video", "chloe", "In Progress", "Medium", 10, 10),
            ("Design welcome pack", "asha", "Todo", "Low", 8, 7),
            ("Build onboarding checklist page", "ben", "Todo", "Low", 6, 18),
        ],
    },
    {
        "name": "Product launch campaign", "created": 8,
        "description": "Tell the world about the new app and website.",
        "tasks": [
            ("Write launch announcement", "maya", "In Progress", "High", 7, 2),
            ("Choose launch date", "chloe", "In Progress", "High", 7, 5),
            ("Plan social media posts", "maya", "Todo", "Medium", 6, 11),
            ("Design campaign banner", "asha", "Todo", "Medium", 6, 13),
            ("Build campaign landing page", "ben", "Todo", "Medium", 5, 16),
            ("Book launch event venue", "maya", "Todo", "Low", 5, 25),
        ],
    },
]

# "raised" and "last" are the days ago of the first and last step.
# Each step: person, "status" or "comment", new status or text.
# {ben} in a text becomes "@Ben Smith".
ISSUES = [
    {
        "project": "Email platform switch", "title": "Some old emails are missing", "severity": "High",
        "reporter": "hannah", "assignee": "daniel", "raised": 60, "last": 50,
        "description": "Emails from before last year did not arrive in the new mailbox.",
        "steps": [
            ("daniel", "status", "In Progress"),
            ("daniel", "comment", "The first copy skipped old folders. I am copying them again, {hannah}."),
            ("daniel", "status", "Resolved"),
            ("hannah", "comment", "Everything is there now. Thank you!"),
            ("admin", "status", "Closed"),
        ],
    },
    {
        "project": "Website redesign", "title": "Homepage images load slowly", "severity": "Low",
        "reporter": "chloe", "assignee": "ben", "raised": 18, "last": 11,
        "description": "The large banner takes about five seconds on a slow connection.",
        "steps": [
            ("ben", "status", "In Progress"),
            ("ben", "comment", "Smaller images are ready. Can you check it, {chloe}?"),
            ("ben", "status", "Resolved"),
            ("admin", "status", "Closed"),
        ],
    },
    {
        "project": "Mobile app launch", "title": "Login button is hidden behind the keyboard", "severity": "High",
        "reporter": "asha", "assignee": "ben", "raised": 12, "last": 3,
        "description": "On small phones the keyboard covers the Log in button.",
        "steps": [
            ("ben", "status", "In Progress"),
            ("ben", "status", "Resolved"),
            ("sofia", "comment", "It still happens on a 5 inch screen, {ben}."),
            ("asha", "status", "Open"),
        ],
    },
    {
        "project": "Mobile app launch", "title": "Wrong icon on the start screen", "severity": "Low",
        "reporter": "ben", "assignee": "asha", "raised": 10, "last": 6,
        "description": "The start screen still shows the old app icon.",
        "steps": [
            ("asha", "status", "Resolved"),
            ("ben", "comment", "The new icon looks great, {asha}."),
            ("asha", "status", "Closed"),
        ],
    },
    {
        "project": "Website redesign", "title": "Contact form sends every message twice", "severity": "Medium",
        "reporter": "admin", "assignee": "ravi", "raised": 9, "last": 4,
        "task": "Connect contact form to the API",
        "description": "Support receives two copies of each message.",
        "steps": [
            ("ravi", "status", "In Progress"),
            ("ravi", "comment", "A double click sent the form twice. The button is now disabled while sending."),
            ("ravi", "status", "Resolved"),
        ],
    },
    {
        "project": "Employee onboarding", "title": "Welcome guide has a broken link", "severity": "Low",
        "reporter": "chloe", "assignee": "hannah", "raised": 8, "last": 6,
        "description": "The link to the holiday policy opens an empty page.",
        "steps": [("hannah", "status", "Resolved")],
    },
    {
        "project": "Cloud migration", "title": "Staging server is running out of disk space", "severity": "High",
        "reporter": "daniel", "assignee": "daniel", "raised": 7, "last": 2,
        "task": "Move staging database",
        "description": "Only 4% is free, so the database copy stops halfway.",
        "steps": [
            ("daniel", "status", "In Progress"),
            ("ravi", "comment", "You can delete the old log files, {daniel}. We do not need them."),
        ],
    },
    {
        "project": "Website redesign", "title": "Pricing page is too wide on small phones", "severity": "High",
        "reporter": "sofia", "assignee": "ben", "raised": 6, "last": 1,
        "description": "The price table is wider than the screen, so the page scrolls sideways.",
        "steps": [
            ("ben", "comment", "Which phone did you use, {sofia}?"),
            ("sofia", "comment", "An iPhone SE, in portrait mode."),
            ("ben", "status", "In Progress"),
        ],
    },
    {
        "project": "Customer support portal", "title": "Imported tickets show the wrong date", "severity": "High",
        "reporter": "priya", "assignee": "ravi", "raised": 5, "last": 2,
        "description": "Old tickets show the day of the import, not the day they were created.",
        "steps": [
            ("ravi", "status", "In Progress"),
            ("ravi", "comment", "Fixed and imported again. Please check your report, {priya}."),
            ("ravi", "status", "Resolved"),
        ],
    },
    {
        "project": "Mobile app launch", "title": "App crashes when a notification is opened", "severity": "Critical",
        "reporter": "sofia", "assignee": "ravi", "raised": 4, "last": 1,
        "description": "Close the app, then tap a notification. The app opens and closes again.",
        "steps": [
            ("ravi", "status", "In Progress"),
            ("ravi", "comment", "I can repeat it on Android. {ben}, does the login screen check the session first?"),
        ],
    },
    {
        "project": "Customer support portal", "title": "Search leaves out closed tickets", "severity": "Medium",
        "reporter": "chloe", "assignee": None, "raised": 3, "last": 3,
        "description": "Agents need closed tickets too, to see earlier answers.",
        "steps": [],
    },
    {
        "project": "Cloud migration", "title": "Backup report email is not sent", "severity": "Medium",
        "reporter": "admin", "assignee": "daniel", "raised": 3, "last": 2,
        "task": "Set up nightly backups",
        "description": "The backup runs, but nobody receives the morning report.",
        "steps": [("admin", "comment", "{daniel}, please send it to the whole infrastructure team.")],
    },
    {
        "project": "Product launch campaign", "title": "Campaign banner uses the old logo", "severity": "Medium",
        "reporter": "maya", "assignee": "asha", "raised": 3, "last": 1,
        "description": "The first draft still has last year's logo.",
        "steps": [("maya", "comment", "{asha}, the new logo is in the brand folder.")],
    },
    {
        # Daniel has no task in this project, so he can open only this issue.
        "project": "Employee onboarding", "title": "New colleagues cannot open the shared calendar", "severity": "Medium",
        "reporter": "hannah", "assignee": "daniel", "raised": 2, "last": 1,
        "description": "Accounts created this month get an access error.",
        "steps": [],
    },
    {
        # Also outside Daniel's own projects.
        "project": "Customer support portal", "title": "Office network is down", "severity": "Critical",
        "reporter": "ben", "assignee": "daniel", "raised": 1, "last": 1,
        "description": "Nobody on the second floor can reach the internet or the ticket system.",
        "steps": [
            ("daniel", "status", "In Progress"),
            ("daniel", "comment", "A network switch has failed. I am replacing it now, {ben}."),
            ("chloe", "comment", "The support team is working from home until it is fixed."),
        ],
    },
]

# Days ago, message, and the people who get it. None means all demo employees.
ANNOUNCEMENTS = [
    (6, "Great work on the website redesign. The new homepage looks fantastic!", ["asha", "ben", "chloe", "maya"]),
    (1, "Please update the status of your tasks before the monthly review.", None),
]

# Coloured boxes for the sample pictures: x, y, width, height, colour.
_WIREFRAME = [
    (0, 0, 640, 56, (91, 63, 214)), (24, 80, 592, 130, (205, 198, 245)),
    (24, 234, 184, 100, (226, 232, 240)), (228, 234, 184, 100, (226, 232, 240)),
    (432, 234, 184, 100, (226, 232, 240)), (24, 352, 592, 24, (148, 163, 184)),
]
_BEFORE_AFTER = [
    (60, 60, 200, 60, (208, 51, 54)), (60, 160, 200, 60, (208, 51, 54)), (60, 260, 200, 60, (208, 51, 54)),
    (260, 186, 120, 8, (100, 116, 139)), (380, 110, 200, 160, (15, 127, 69)),
]

# Each file: project, task (None for a project file), uploader, days ago, file name, contents.
# A list of boxes makes a PNG picture. A list of text lines makes a PDF page.
FILES = [
    ("Annual report", None, "liam", 60, "annual-report.pdf",
     ["Annual report", "Revenue grew by 12 percent.", "We welcomed 34 new customers."]),
    ("Website redesign", "Create homepage wireframes", "asha", 40, "homepage-wireframe.png", _WIREFRAME),
    ("Website redesign", None, "chloe", 38, "design-brief.pdf",
     ["Website redesign brief", "1. Pages load in under two seconds.", "2. Every page works on a phone."]),
    ("Cloud migration", None, "daniel", 14, "servers-before-and-after.png", _BEFORE_AFTER),
    ("Cloud migration", "Move staging database", "daniel", 9, "migration-steps.pdf",
     ["Staging migration steps", "1. Make a backup.", "2. Copy the database.", "3. Test, then switch over."]),
    ("Employee onboarding", None, "hannah", 5, "first-week-checklist.pdf",
     ["First week checklist", "Day 1: laptop, accounts and welcome lunch.", "Day 2: meet your team."]),
]
