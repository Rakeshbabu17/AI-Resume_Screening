
"""
Central skill dictionary for the AI Resume Screening System.

Each dictionary key is the canonical skill name.
Each value contains accepted variations and aliases.

Avoid ambiguous short aliases because they can create false matches.
"""

SKILL_ALIASES = {

    # ==================================================
    # 1. PROGRAMMING LANGUAGES
    # ==================================================

    "Python": ["python", "python programming"],
    "Java": ["java", "java programming"],
    "JavaScript": ["javascript", "java script"],
    "TypeScript": ["typescript", "type script"],
    "C": ["c programming", "c language"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "c sharp"],
    "PHP": ["php"],
    "Ruby": ["ruby"],
    "Go": ["golang", "go programming"],
    "Rust": ["rust programming"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift programming"],
    "R Programming": ["r programming", "r language"],
    "Scala": ["scala"],
    "Dart": ["dart"],
    "Objective-C": ["objective-c", "objective c"],
    "Shell Scripting": ["shell scripting", "bash scripting"],
    "PowerShell": ["powershell", "power shell"],

    # ==================================================
    # 2. FRONTEND DEVELOPMENT
    # ==================================================

    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "React": ["react", "react.js", "reactjs"],
    "Angular": ["angular", "angularjs"],
    "Vue.js": ["vue.js", "vuejs"],
    "Next.js": ["next.js", "nextjs"],
    "Nuxt.js": ["nuxt.js", "nuxtjs"],
    "Bootstrap": ["bootstrap"],
    "Tailwind CSS": ["tailwind css", "tailwindcss"],
    "SASS": ["sass"],
    "SCSS": ["scss"],
    "jQuery": ["jquery"],
    "Redux": ["redux"],
    "Webpack": ["webpack"],
    "Vite": ["vite"],
    "Material UI": ["material ui", "mui"],
    "Responsive Web Design": ["responsive web design"],

    # ==================================================
    # 3. BACKEND DEVELOPMENT
    # ==================================================

    "Node.js": ["node.js", "nodejs"],
    "Express.js": ["express.js", "expressjs"],
    "FastAPI": ["fastapi", "fast api"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Spring Boot": ["spring boot"],
    "Spring Framework": ["spring framework"],
    "ASP.NET": ["asp.net", "asp net"],
    ".NET": [".net", "dotnet"],
    "Laravel": ["laravel"],
    "Ruby on Rails": ["ruby on rails", "rails framework"],
    "REST API": ["rest api", "restful api", "restful services"],
    "GraphQL": ["graphql"],
    "Microservices": ["microservices", "microservice architecture"],
    "WebSockets": ["websocket", "websockets"],

    # ==================================================
    # 4. MOBILE DEVELOPMENT
    # ==================================================

    "Android Development": ["android development"],
    "iOS Development": ["ios development"],
    "React Native": ["react native"],
    "Flutter": ["flutter"],
    "Android Studio": ["android studio"],
    "Xamarin": ["xamarin"],
    "Ionic": ["ionic framework"],
    "Jetpack Compose": ["jetpack compose"],
    "SwiftUI": ["swiftui"],

    # ==================================================
    # 5. DATABASES AND DATA ENGINEERING
    # ==================================================

    "SQL": ["sql", "structured query language"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Microsoft SQL Server": ["microsoft sql server", "sql server"],
    "Oracle Database": ["oracle database", "oracle db"],
    "SQLite": ["sqlite"],
    "MongoDB": ["mongodb", "mongo database"],
    "Redis": ["redis"],
    "Cassandra": ["cassandra", "apache cassandra"],
    "DynamoDB": ["dynamodb", "amazon dynamodb"],
    "Elasticsearch": ["elasticsearch", "elastic search"],
    "Firebase": ["firebase"],
    "Snowflake": ["snowflake"],
    "Databricks": ["databricks"],
    "Apache Spark": ["apache spark", "pyspark"],
    "Apache Hadoop": ["apache hadoop", "hadoop"],
    "Apache Kafka": ["apache kafka", "kafka"],
    "Apache Airflow": ["apache airflow", "airflow"],
    "ETL": ["etl", "extract transform load"],
    "Data Warehousing": ["data warehousing", "data warehouse"],
    "Data Pipelines": ["data pipelines", "data pipeline"],
    "dbt": ["dbt", "data build tool"],

    # ==================================================
    # 6. DATA ANALYTICS AND BUSINESS INTELLIGENCE
    # ==================================================

    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Microsoft Excel": ["excel", "microsoft excel", "ms excel"],
    "Advanced Excel": ["advanced excel"],
    "Google Sheets": ["google sheets"],
    "Looker": ["looker"],
    "Looker Studio": ["looker studio", "google data studio"],
    "Qlik Sense": ["qlik sense"],
    "QlikView": ["qlikview"],
    "Data Analysis": ["data analysis"],
    "Data Analytics": ["data analytics"],
    "Business Analytics": ["business analytics"],
    "Business Intelligence": ["business intelligence"],
    "Data Visualization": ["data visualization"],
    "Statistical Analysis": ["statistical analysis"],
    "Exploratory Data Analysis": [
        "exploratory data analysis",
        "eda"
    ],
    "Reporting": ["reporting", "business reporting"],
    "KPI Reporting": ["kpi reporting"],

    # ==================================================
    # 7. ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING
    # ==================================================

    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "Artificial Intelligence": ["artificial intelligence"],
    "Generative AI": ["generative ai", "gen ai"],
    "Natural Language Processing": [
        "natural language processing",
        "nlp"
    ],
    "Computer Vision": ["computer vision"],
    "Neural Networks": ["neural networks", "neural network"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "Keras": ["keras"],
    "OpenCV": ["opencv", "open cv"],
    "Hugging Face": ["hugging face"],
    "LangChain": ["langchain"],
    "LlamaIndex": ["llamaindex", "llama index"],
    "Large Language Models": [
        "large language models",
        "large language model",
        "llm",
        "llms"
    ],
    "Prompt Engineering": ["prompt engineering"],
    "Retrieval Augmented Generation": [
        "retrieval augmented generation",
        "rag"
    ],
    "Vector Databases": ["vector databases", "vector database"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Matplotlib": ["matplotlib"],
    "Seaborn": ["seaborn"],
    "Jupyter Notebook": ["jupyter notebook", "jupyter notebooks"],

    # ==================================================
    # 8. CLOUD COMPUTING
    # ==================================================

    "AWS": ["aws", "amazon web services"],
    "Microsoft Azure": ["azure", "microsoft azure"],
    "Google Cloud Platform": [
        "google cloud platform",
        "google cloud",
        "gcp"
    ],
    "Amazon EC2": ["amazon ec2", "ec2"],
    "Amazon S3": ["amazon s3", "s3"],
    "AWS Lambda": ["aws lambda"],
    "Azure DevOps": ["azure devops"],
    "Google Kubernetes Engine": [
        "google kubernetes engine",
        "gke"
    ],
    "Cloud Computing": ["cloud computing"],
    "Cloud Architecture": ["cloud architecture"],
    "Serverless Computing": ["serverless computing"],

    # ==================================================
    # 9. DEVOPS AND CI/CD
    # ==================================================

    "Git": ["git", "git version control"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "Bitbucket": ["bitbucket"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Jenkins": ["jenkins"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Puppet": ["puppet"],
    "Chef": ["chef"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous delivery"],
    "GitHub Actions": ["github actions"],
    "GitLab CI": ["gitlab ci", "gitlab ci/cd"],
    "Argo CD": ["argo cd", "argocd"],
    "Helm": ["helm"],
    "Prometheus": ["prometheus"],
    "Grafana": ["grafana"],
    "Linux": ["linux"],
    "Ubuntu": ["ubuntu"],
    "Nginx": ["nginx"],
    "Apache HTTP Server": ["apache http server"],
    "Infrastructure as Code": ["infrastructure as code"],

    # ==================================================
    # 10. CYBERSECURITY AND NETWORKING
    # ==================================================

    "Cybersecurity": ["cybersecurity", "cyber security"],
    "Information Security": ["information security"],
    "Network Security": ["network security"],
    "Ethical Hacking": ["ethical hacking"],
    "Penetration Testing": ["penetration testing", "pentesting"],
    "Vulnerability Assessment": ["vulnerability assessment"],
    "OWASP": ["owasp"],
    "SIEM": ["siem"],
    "Firewall Management": ["firewall management"],
    "TCP/IP": ["tcp/ip", "tcp ip"],
    "DNS": ["dns", "domain name system"],
    "HTTP": ["http"],
    "HTTPS": ["https"],
    "VPN": ["vpn", "virtual private network"],
    "Load Balancing": ["load balancing"],
    "Network Administration": ["network administration"],

    # ==================================================
    # 11. SOFTWARE TESTING AND AUTOMATION
    # ==================================================

    "Manual Testing": ["manual testing"],
    "Software Testing": ["software testing"],
    "Automation Testing": ["automation testing"],
    "Selenium": ["selenium"],
    "Playwright": ["playwright"],
    "Cypress": ["cypress"],
    "Appium": ["appium"],
    "Pytest": ["pytest"],
    "JUnit": ["junit"],
    "TestNG": ["testng"],
    "API Testing": ["api testing", "rest api testing"],
    "Postman": ["postman"],
    "SoapUI": ["soapui", "soap ui"],
    "Performance Testing": ["performance testing"],
    "JMeter": ["jmeter", "apache jmeter"],
    "Load Testing": ["load testing"],
    "Regression Testing": ["regression testing"],
    "Unit Testing": ["unit testing"],
    "Integration Testing": ["integration testing"],
    "Bug Tracking": ["bug tracking"],
    "Jira": ["jira"],

    # ==================================================
    # 12. ENTERPRISE PLATFORMS AND TOOLS
    # ==================================================

    "SAP": ["sap"],
    "SAP ABAP": ["sap abap", "abap"],
    "SAP HANA": ["sap hana", "hana database"],
    "Salesforce": ["salesforce"],
    "ServiceNow": ["servicenow", "service now"],
    "Microsoft Power Platform": ["microsoft power platform"],
    "Power Apps": ["power apps"],
    "Power Automate": ["power automate"],
    "SharePoint": ["sharepoint"],
    "Microsoft Azure Active Directory": [
        "azure active directory",
        "microsoft entra id"
    ],
    "Active Directory": ["active directory"],

    # ==================================================
    # 13. PROJECT MANAGEMENT AND DEVELOPMENT TOOLS
    # ==================================================

    "Jira Software": ["jira software"],
    "Confluence": ["confluence"],
    "Agile Methodology": ["agile methodology", "agile"],
    "Scrum": ["scrum"],
    "Kanban": ["kanban"],
    "Maven": ["maven"],
    "Gradle": ["gradle"],
    "npm": ["npm"],
    "Yarn": ["yarn"],
    "Visual Studio Code": ["visual studio code", "vscode"],
    "IntelliJ IDEA": ["intellij idea"],
    "Eclipse IDE": ["eclipse ide"],
    "PostgreSQL Administration": ["postgresql administration"],
}

# Canonical list used by other application modules.
SKILLS_LIST = list(SKILL_ALIASES.keys())
