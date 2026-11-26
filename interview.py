
# ==========================================
# AI PLACEMENT ASSISTANT
# MOCK INTERVIEW QUESTION BANK
# ==========================================

INTERVIEW_QUESTIONS = {

    "Java": [
        {
            "question": "What is the difference between JDK, JRE and JVM?",
            "keywords": [
                "jdk", "jre", "jvm", "development",
                "runtime", "virtual machine"
            ],
            "model_answer": (
                "JDK is the Java Development Kit used to develop Java "
                "applications. JRE provides the environment to run Java "
                "applications. JVM executes Java bytecode."
            )
        },
        {
            "question": "What is inheritance in Java?",
            "keywords": [
                "inheritance", "parent", "child", "class",
                "extends", "reuse"
            ],
            "model_answer": (
                "Inheritance is an OOP concept where one class acquires "
                "the properties and methods of another class. Java uses "
                "the extends keyword for class inheritance."
            )
        },
        {
            "question": "What is the difference between == and equals()?",
            "keywords": [
                "reference", "value", "equals", "object",
                "comparison", "content"
            ],
            "model_answer": (
                "The == operator compares primitive values or object "
                "references. The equals() method is used to compare "
                "object equality, depending on its implementation."
            )
        }
    ],

    "Python": [
        {
            "question": "What is the difference between a list and a tuple?",
            "keywords": [
                "list", "tuple", "mutable", "immutable",
                "change", "elements"
            ],
            "model_answer": (
                "A list is mutable, meaning its elements can be changed. "
                "A tuple is immutable, meaning its elements cannot be "
                "changed after creation."
            )
        },
        {
            "question": "What are Python dictionaries?",
            "keywords": [
                "dictionary", "key", "value", "pair",
                "mutable", "mapping"
            ],
            "model_answer": (
                "A dictionary is a mutable data structure that stores "
                "data in key-value pairs. Keys must be unique."
            )
        },
        {
            "question": "What is the purpose of a Python function?",
            "keywords": [
                "function", "def", "reusable", "code",
                "parameter", "return"
            ],
            "model_answer": (
                "A function is a reusable block of code designed to "
                "perform a particular task. Python functions are "
                "defined using the def keyword."
            )
        }
    ],

    "SQL": [
        {
            "question": "What is the difference between WHERE and HAVING?",
            "keywords": [
                "where", "having", "rows", "groups",
                "aggregate", "group by", "filter"
            ],
            "model_answer": (
                "WHERE filters individual rows before grouping. "
                "HAVING filters groups after GROUP BY and is commonly "
                "used with aggregate functions."
            )
        },
        {
            "question": "What is a primary key?",
            "keywords": [
                "primary", "key", "unique", "null",
                "identify", "record", "row"
            ],
            "model_answer": (
                "A primary key uniquely identifies each row in a table. "
                "It cannot contain duplicate or NULL values."
            )
        },
        {
            "question": "What is the difference between DELETE and DROP?",
            "keywords": [
                "delete", "drop", "rows", "table",
                "data", "structure"
            ],
            "model_answer": (
                "DELETE removes rows from a table, optionally using "
                "a WHERE condition. DROP removes the database object "
                "itself, such as a table."
            )
        }
    ],

    "DSA": [
        {
            "question": "What is the time complexity of binary search?",
            "keywords": [
                "binary search", "log n", "logarithmic",
                "sorted", "half", "divide"
            ],
            "model_answer": (
                "Binary search has O(log n) time complexity. "
                "It repeatedly divides the search space in half "
                "and requires sorted data."
            )
        },
        {
            "question": "What is the difference between a stack and a queue?",
            "keywords": [
                "stack", "queue", "lifo", "fifo",
                "last", "first", "in", "out"
            ],
            "model_answer": (
                "A stack follows LIFO (Last In, First Out), while "
                "a queue follows FIFO (First In, First Out)."
            )
        },
        {
            "question": "What is a linked list?",
            "keywords": [
                "linked list", "node", "data",
                "pointer", "next", "memory"
            ],
            "model_answer": (
                "A linked list is a linear data structure made up of "
                "nodes. Each node stores data and a reference to "
                "the next node."
            )
        }
    ],

    "HR": [
        {
            "question": "Tell me about yourself.",
            "keywords": [
                "education", "skills", "project",
                "experience", "goal", "strength"
            ],
            "model_answer": (
                "Introduce yourself, explain your education, mention "
                "your technical skills and projects, and describe "
                "your career goals."
            )
        },
        {
            "question": "Why should we hire you?",
            "keywords": [
                "skills", "learn", "teamwork",
                "adapt", "contribute", "strength"
            ],
            "model_answer": (
                "Explain how your skills, willingness to learn, "
                "teamwork and problem-solving abilities can help "
                "the organization."
            )
        },
        {
            "question": "What are your strengths?",
            "keywords": [
                "communication", "problem solving",
                "teamwork", "adaptability", "learning",
                "discipline", "consistent"
            ],
            "model_answer": (
                "Mention genuine strengths such as problem-solving, "
                "communication, teamwork and adaptability. Give "
                "examples to support your answer."
            )
        }
    ]
}


# ==========================================
# ANSWER EVALUATION
# ==========================================

def evaluate_answer(answer, question):

    answer = answer.lower().strip()

    keywords = question["keywords"]

    if not answer:
        return {
            "score": 0,
            "matched": [],
            "missing": keywords,
            "feedback": "You did not provide an answer."
        }

    matched = [
        keyword for keyword in keywords
        if keyword.lower() in answer
    ]

    missing = [
        keyword for keyword in keywords
        if keyword.lower() not in answer
    ]

    score = round((len(matched) / len(keywords)) * 100)

    if score >= 75:
        feedback = "Excellent! You covered most of the expected concepts."
    elif score >= 50:
        feedback = "Good attempt. Add more important technical concepts."
    elif score >= 25:
        feedback = "Your answer needs improvement. Review the model answer."
    else:
        feedback = "Your answer is incomplete. Try explaining the concept again."

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "feedback": feedback
    }
