import psycopg2
from app.core.config import settings
import logging
from app.core.logging_config import setup_logging
from app.services.utils import SentenceTransformerService
setup_logging()
import random

class DatabaseManager:
    def __init__(self):
        self.connection = psycopg2.connect(
            user=settings.SQL_USER,
            password=settings.SQL_PASSWORD,
            host=settings.SQL_HOST,
            port=settings.SQL_PORT,
            database=settings.SQL_DATABASE
        )

    def connect_db(self):
        if self.connection is None or self.connection.closed != 0:
            self.connection = psycopg2.connect(
                user=settings.SQL_USER,
                password=settings.SQL_PASSWORD,
                host=settings.SQL_HOST,
                port=settings.SQL_PORT,
                database=settings.SQL_DATABASE
            )
        return self.connection

    def close_connection(self):
        if self.connection:
            self.connection.close()
            self.connection = None

    # content manager - test data
    def insert_modules(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 'Module1', 1),
            (2, 'Module2', 1),
            (3, 'Module3', 1),
            (4, 'Module4', 1),
            (5, 'Module5', 1),
        ]
        for i, row in enumerate(data):
            cur.execute("""
                INSERT INTO modules (id, name, organisation_id)
                VALUES (%s, %s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('modules', 'id'), (SELECT MAX(id) FROM modules))")
            conn.commit()
            logging.info(f"Module {row[0]} inserted successfully.")
        cur.close()
        conn.close()


    def insert_sections(self):
        conn = self.connect_db()
        cur = conn.cursor()

        model = SentenceTransformerService().get_sentence_transformer()
        
        data = [
            (1, 'section1', 'Whether you work on your own or with thousands of other developers, using React feels the same. It is designed to let you seamlessly combine components written by independent people, teams, and organizations. This markup syntax is called JSX. It is a JavaScript syntax extension popularized by React. Putting JSX markup close to related rendering logic makes React components easy to create, maintain, and delete.', 'react,javascript', 1, 1, 'learning'),
            (2, 'section2', 'React components receive data and return what should appear on the screen. You can pass them new data in response to an interaction, like when the user types into an input. React will then update the screen to match the new data. React is also an architecture. Frameworks that implement it let you fetch data in asynchronous components that run on the server or even during the build. Read data from a file or a database, and pass it down to your interactive components.', 'react, database', 1, 2, 'learning'),
            (3, 'section3', 'Data Management: SQL is essential for managing and manipulating data in the vast majority of databases used by businesses and applications. Data Analysis: Data analysts frequently use SQL to access and analyze large datasets directly from their source. Foundation for Relational Databases: SQL is the standard language for relational database management systems (RDBMS) like Oracle, MySQL, PostgreSQL, and SQL Server. ', 'sql, database', 1, 3, 'scenario'),
            (4, 'section4', 'PySpark is the Python API for Apache Spark, a powerful open-source, distributed computing framework designed for large-scale data processing and analytics. It allows Python developers to leverage the capabilities of Spark', 'pyspark, python', 1, 4, 'scenario'),
            (5, 'section5', 'TypeScript builds on JavaScript by adding syntax for types. Types help describe what kinds of values you’re working with, making your code more robust and readable. It also enables great tooling experiences like autocompletion, navigation, and refactoring.', 'typescript, javascript', 1, 5, 'learning'),
            (6, 'section6', 'Git is a distributed version control system that tracks changes in any set of files. It helps coordinate work among programmers collaboratively developing source code. GitHub, GitLab, and Bitbucket are popular platforms built around Git.', 'git, version control', 1, 6, 'learning'),
            (7, 'section7', 'Docker simplifies application deployment by using containers to package software with all its dependencies. This ensures consistency across multiple development and production environments.', 'docker, devops', 1, 7, 'learning'),
            (8, 'section8', 'CI/CD automates software delivery processes. Continuous Integration ensures frequent integration of code changes, while Continuous Deployment automates the release of those changes to production.', 'ci, cd, devops', 1, 8, 'learning'),
            (9, 'section9', 'Node.js allows developers to build scalable network applications using JavaScript on the server-side. It uses an event-driven, non-blocking I/O model that makes it lightweight and efficient.', 'nodejs, backend', 1, 9, 'learning'),
            (10, 'section10', 'Machine Learning enables computers to learn patterns from data and make predictions or decisions. Popular libraries include TensorFlow and Scikit-learn.', 'machine learning, ai', 2, 10, 'scenario'),
            (11, 'section11', 'PostgreSQL is a powerful, open-source relational database system. It supports advanced data types and performance optimization features like indexing and full-text search.', 'postgresql, database', 2, 11, 'scenario'),
            (12, 'section12', 'REST APIs follow a set of principles that enable applications to communicate over HTTP using standard methods like GET, POST, PUT, and DELETE.', 'api, rest', 3, 12, 'learning'),
            (13, 'section13', 'GraphQL is a query language for your API, giving clients the power to ask for exactly what they need and nothing more. It enables more efficient data fetching compared to REST.', 'graphql, api', 3, 13, 'learning'),
            (14, 'section14', 'Kubernetes automates container deployment, scaling, and management. It works with container runtimes like Docker to run applications reliably across clusters.', 'kubernetes, devops', 4, 14, 'scenario')
        ]

        for row in data:
            section_id, name, description, tags, module_id, order, section_type = row
            print(description)

            input_text = f"{name} {description} {tags}"
            print(input_text)
            embedding = model.encode(input_text).tolist()

            cur.execute("""
                INSERT INTO sections (id, name, description, tags, module_id, "order", type, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (section_id, name, description, tags, module_id, order, section_type, embedding))
            cur.execute("SELECT setval(pg_get_serial_sequence('sections', 'id'), (SELECT MAX(id) FROM sections))")
            conn.commit()
            logging.info(f"Section {section_id} inserted successfully.")

        cur.close()
        conn.close()


    def insert_learnings(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 1),
            (2, 2),
            (3, 5),
            (4, 6),
            (5, 7),
            (6, 8),
            (7, 9),
            (8, 12),
            (9, 13)
        ]
        for row in data:
            cur.execute("""
                INSERT INTO learnings (id, section_id)
                VALUES (%s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('learnings', 'id'), (SELECT MAX(id) FROM learnings))")
            conn.commit()
            logging.info(f"Learning {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    def insert_videos(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 'https://example.com/vid1.mp4', 'https://example.com/thumb1.jpg',
            'This video introduces the basics of React and JSX. Learn how components are structured and rendered on the DOM. We also cover how virtual DOM works.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1800),

            (2, 'https://example.com/vid2.mp4', 'https://example.com/thumb2.jpg',
            'This video covers state management and component communication in React. Learn how props and state flow through components.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1500),

            (3, 'https://example.com/vid3.mp4', 'https://example.com/thumb3.jpg',
            'Explore the fundamentals of SQL and relational databases. This video walks through SELECT queries and joins.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1600),

            (4, 'https://example.com/vid4.mp4', 'https://example.com/thumb4.jpg',
            'This video introduces PySpark, its architecture and how to use RDDs and DataFrames.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1200),

            (5, 'https://example.com/vid5.mp4', 'https://example.com/thumb5.jpg',
            'Understand TypeScript types, interfaces, and how it benefits large codebases.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            2000),

            (6, 'https://example.com/vid6.mp4', 'https://example.com/thumb6.jpg',
            'A deep dive into REST API design and how to build them using FastAPI.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1700),

            (7, 'https://example.com/vid7.mp4', 'https://example.com/thumb7.jpg',
            'Understanding Git workflow: cloning, branching, committing, and pushing to remote.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1400),

            (8, 'https://example.com/vid8.mp4', 'https://example.com/thumb8.jpg',
            'Learn how to write unit tests in Python using the built-in unittest framework and pytest.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            2100),

            (9, 'https://example.com/vid9.mp4', 'https://example.com/thumb9.jpg',
            'This video explains basic machine learning concepts like training data, models, and evaluation metrics.',
            'The.Librarians.The.Next.Chapter.S01E12.720p.x264-FENiX.srt',
            1300),
        ]
        for row in data:
            cur.execute("""
                INSERT INTO videos (id, link, thumbnail_link, transcript, captions_link, duration)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, row)
            conn.commit()
            cur.execute("SELECT setval(pg_get_serial_sequence('videos', 'id'), (SELECT MAX(id) FROM videos))")
            logging.info(f"Video {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    def insert_learning_videos(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 1, 1),
            (2, 2, 2),
            (3, 3, 3),
            (4, 4, 4),
            (5, 5, 5),
            (6, 6, 6),
            (7, 7, 7),
            (8, 8, 8),
            (9, 9, 9)
        ]
        for row in data:
            cur.execute("""
                INSERT INTO learning_videos (id, learning_id, video_id)
                VALUES (%s, %s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('learning_videos', 'id'), (SELECT MAX(id) FROM learning_videos))")
            conn.commit()
            logging.info(f"LearningVideo {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    def insert_scenarios(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 3, 'content: SQL is foundational for database use. situation: You’re building a data dashboard. subject: Query optimization.'),
            (2, 4, 'content: PySpark allows big data processing. situation: Data engineer processes logs. subject: RDD vs DataFrame.'),
            (3, 10, 'content: ML enables predictions from data. situation: A bank wants to predict loan defaults. subject: Supervised learning.'),
            (4, 11, 'content: PostgreSQL supports advanced queries. situation: Need full-text search. subject: Indexing techniques.'),
            (5, 14, 'content: Kubernetes automates deployment. situation: Your microservices need auto-scaling. subject: Cluster management.')
        ]
        for row in data:
            cur.execute("""
                INSERT INTO scenarios (id, section_id, introduction)
                VALUES (%s, %s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('scenarios', 'id'), (SELECT MAX(id) FROM scenarios))")
            conn.commit()
            logging.info(f"Scenario {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    def insert_scenario_steps(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 1, 1, 1, 'Write basic SELECT queries to retrieve columns from a table.', 'Intro to SELECT'),
            (2, 1, 2, 2, 'Apply WHERE clauses to filter records based on conditions.', 'Using WHERE'),
            (3, 1, 3, 3, 'Sort results using ORDER BY clause.', 'Ordering Results'),
            (4, 2, 1, 4, 'Initialize SparkContext and create RDD from a file.', 'Creating RDDs'),
            (5, 2, 2, 5, 'Apply transformation functions such as map and filter.', 'Transformations'),
            (6, 2, 3, 6, 'Use actions like collect and count to get results.', 'RDD Actions'),
            (7, 3, 1, 7, 'Split dataset into training and testing sets.', 'Train/Test Split'),
            (8, 3, 2, 8, 'Train a decision tree classifier using training data.', 'Model Training'),
            (9, 3, 3, 9, 'Evaluate accuracy using test set and confusion matrix.', 'Model Evaluation'),
            (10, 4, 1, 1, 'Create indexes on text columns for full-text search.', 'Creating Indexes'),
            (11, 4, 2, 2, 'Write a query using the `to_tsvector` and `plainto_tsquery` functions.', 'FTS Querying'),
            (12, 4, 3, 3, 'Use EXPLAIN to analyze query performance.', 'Query Performance'),
            (13, 5, 1, 4, 'Create a deployment manifest for a containerized app.', 'Deployment YAML'),
            (14, 5, 2, 5, 'Expose the app using a Kubernetes service.', 'Expose with Service'),
            (15, 5, 3, 6, 'Use `kubectl` to apply the deployment and verify pods.', 'Deploy and Monitor')
        ]

        for row in data:
            cur.execute("""
                INSERT INTO scenario_steps (id, scenario_id, step_number, learning_id, description, name)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('scenario_steps', 'id'), (SELECT MAX(id) FROM scenario_steps))")
            conn.commit()
            logging.info(f"scenario_steps {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    def insert_key_takeaways(self):
        conn = self.connect_db()
        cur = conn.cursor()
        data = [
            (1, 1, 'JSX makes React readable., Reusable components., Virtual DOM improves performance.'),
            (2, 2, 'Components manage their own state., Server-side rendering., Reusable logic with hooks.'),
            (3, 3, 'SQL is the language for RDBMS., Ideal for structured data., Used in analytics pipelines.'),
            (4, 4, 'PySpark handles large data., APIs for transformation., Supports machine learning.'),
            (5, 5, 'Types help prevent bugs., Better developer tooling., Improves readability.'),
            (6, 10, 'ML requires clean data., Training & evaluation., Used for predictions.')
        ]
        for row in data:
            cur.execute("""
                INSERT INTO key_takeaways (id, section_id, takeaway)
                VALUES (%s, %s, %s)
            """, row)
            cur.execute("SELECT setval(pg_get_serial_sequence('key_takeaways', 'id'), (SELECT MAX(id) FROM key_takeaways))")
            conn.commit()
            logging.info(f"key_takeaways {row[0]} inserted successfully.")
        cur.close()
        conn.close()

    # search training and search analytics test data for individual user and supervisor
    # def insert_search_logs(self):
    #     conn = self.connect_db()
    #     cur = conn.cursor()
    #     questions = [
    #         "How do I learn React?",
    #         "What is a database?",
    #         "What is JavaScript?",
    #         "JavaScript",
    #         "Database",
    #         "React",
    #         "Architecture",
    #         "What is a framework?",
    #         "What is a file?",
    #         "Frontend vs Backend",
    #         "SQL vs NoSQL",
    #         "State management in React",
    #         "Async/Await in JS",
    #         "REST API",
    #         "Component lifecycle",
    #         "What is Redux?",
    #         "Hooks in React",
    #         "Responsive design",
    #         "How browsers work?",
    #         "Web security basics"
    #     ]
    #     data = []
    #     search_id = 1
    #     for user_id in range(1, 6):
    #         user_questions = random.sample(questions, 15)
    #         for question in user_questions:
    #             data.append((search_id, user_id, question))
    #             search_id += 1
    #     for row in data:
    #         cur.execute("""
    #             INSERT INTO search_logs (id, user_id, question)
    #             VALUES (%s, %s, %s)
    #         """, row)
    #         cur.execute("SELECT setval(pg_get_serial_sequence('search_logs', 'id'), (SELECT MAX(id) FROM search_logs))")
    #         conn.commit()
    #         logging.info(f"search_logs {row[0]} inserted successfully.")
    #     cur.close()
    #     conn.close()

    # test data for progress and training hub screens
    # def insert_user_activity_logs(self):
    #     conn = self.connect_db()
    #     cur = conn.cursor()
    #     data = [(1, 1, 3, 75, 0),
    #             (2, 1, 4 , 40, 0),
    #             (3, 2, 1, 100, 2),
    #             (4, 2, 2, 70, 0),
    #             (5, 2, 3, 15, 0),
    #             (6, 2, 4, 90, 0)]
    #     for row in data:
    #         cur.execute("""
    #             INSERT INTO user_activity_logs (id, user_id, section_id, progress, views)
    #             VALUES (%s, %s, %s, %s, %s)
    #         """, row)
    #         cur.execute("SELECT setval(pg_get_serial_sequence('user_activity_logs', 'id'), (SELECT MAX(id) FROM user_activity_logs))")
    #         conn.commit()
    #         logging.info(f"user_activity_logs {row[0]} inserted successfully.")
    #     cur.close()
    #     conn.close()

    # module assignment test data
    # def insert_user_module_assignments(self):
    #     conn = self.connect_db()
    #     cur = conn.cursor()
    #     data = [(1, 3, 1, 3),
    #             (2, 3, 1, 4),
    #             (3, 2, 1, 1),
    #             (4, 2, 1, 2),
    #             (5, 2, 1, 3),
    #             (6, 2, 1, 4),
    #             (7, 3, 1, 5),
    #             (8, 3, 1, 6),
    #             (9, 3, 1, 7),
    #             (10, 3, 1, 8),
    #             (11, 3, 1, 9),
    #             (12, 2, 1, 5),
    #             (13, 2, 1, 6),
    #             (14, 2, 1, 7),
    #             (15, 3, 2, 10),
    #             (16, 3, 2, 11),
    #             (17, 3, 3, 12),
    #             (18, 3, 3, 13),
    #             (19, 3, 4, 14),
    #             (20, 3, 1, 1),
    #             (21, 2, 2, 10),
    #             (22, 2, 2, 11),
    #             (23, 2, 1, 9),
    #             (24, 2, 1, 8),
    #             ]
    #     for row in data:
    #         cur.execute("""
    #             INSERT INTO user_module_assignments (id, org_user_role_id, module_id, section_id)
    #             VALUES (%s, %s, %s, %s)
    #         """, row)
    #         cur.execute("SELECT setval(pg_get_serial_sequence('user_module_assignments', 'id'), (SELECT MAX(id) FROM user_module_assignments))")
    #         conn.commit()
    #         logging.info(f"user_module_assignments {row[0]} inserted successfully.")
    #     cur.close()
    #     conn.close()

    # user favorite symbol test data and trainging hub screen
    # def insert_user_favorites(self):
    #     conn = self.connect_db()
    #     cur = conn.cursor()
    #     data = [(1, 1, 1), (2, 2, 2), (3, 3, 3), (4, 4, 4), (5, 2, 4), (6, 5, 1)]
    #     for row in data:
    #         cur.execute("""
    #             INSERT INTO user_favorites (id, user_id, section_id)
    #             VALUES (%s, %s, %s)
    #         """, row)
    #         cur.execute("SELECT setval(pg_get_serial_sequence('user_favorites', 'id'), (SELECT MAX(id) FROM user_favorites))")
    #         conn.commit()
    #         logging.info(f"user_favorites {row[0]} inserted successfully.")
    #     cur.close()
    #     conn.close()

    # view count, frequent, watch history test data
    # def insert_view_logs(self):
    #     conn = self.connect_db()
    #     cur = conn.cursor()
    #     data = [(1, 1, 3, True), 
    #             (2, 1, 4, False), 
    #             (3, 2, 1, True), 
    #             (4, 2, 2, False), 
    #             (5, 3, 1, True), 
    #             (6, 3, 2, False),
    #             (7, 4, 1, True), 
    #             (8, 4, 2, False),
    #             (9, 5, 1, True), 
    #             (10, 5, 2, False),
    #             (11, 5, 3, True), 
    #             (12, 5, 4, False)]
    #     for row in data:
    #         cur.execute("""
    #             INSERT INTO view_logs (id, user_id, section_id, is_searched)
    #             VALUES (%s, %s, %s, %s)
    #         """, row)
    #         cur.execute("SELECT setval(pg_get_serial_sequence('view_logs', 'id'), (SELECT MAX(id) FROM view_logs))")
    #         conn.commit()
        #     logging.info(f"view_logs {row[0]} inserted successfully.")
        # cur.close()
        # conn.close()


if __name__ == "__main__":
    data = DatabaseManager()
    data.insert_modules()
    data.insert_sections()
    data.insert_learnings()
    data.insert_videos()
    data.insert_learning_videos()
    data.insert_scenarios()
    data.insert_scenario_steps()
    # data.insert_search_logs()
    # data.insert_user_activity_logs()
    # data.insert_user_module_assignments()
    # data.insert_user_favorites()
    data.insert_key_takeaways()
    # data.insert_view_logs()

    
    
# python -m app.core.data.insert_data