
QUESTION_BANK = [
    {
        "question_id": 1,
        "title": "Two Sum",
        "difficulty": "Easy",
        "method_name": "twoSum",
        "description": (
            "Given an array of integers nums and an integer target, "
            "return the indices of the two numbers such that they add "
            "up to target. You may assume that each input has exactly "
            "one solution, and you may not use the same element twice."
        ),
        "examples": [
            {
                "input": "nums = [2, 7, 11, 15], target = 9",
                "output": "[0, 1]",
                "explanation": "nums[0] + nums[1] = 2 + 7 = 9."
            },
            {
                "input": "nums = [3, 2, 4], target = 6",
                "output": "[1, 2]",
                "explanation": "nums[1] + nums[2] = 2 + 4 = 6."
            },
            {
                "input": "nums = [3, 3], target = 6",
                "output": "[0, 1]",
                "explanation": "The two elements at indices 0 and 1 add up to 6."
            }
        ],
        "constraints": [
            "2 <= nums.length <= 10^4",
            "-10^9 <= nums[i] <= 10^9",
            "-10^9 <= target <= 10^9",
            "Only one valid answer exists."
        ],
        "test_cases": [
            {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
            {"args": [[3, 2, 4], 6], "expected": [1, 2]},
            {"args": [[3, 3], 6], "expected": [0, 1]},
        ],
    },
    {
        "question_id": 20,
        "title": "Valid Parentheses",
        "difficulty": "Easy",
        "method_name": "isValid",
        "description": (
            "Given a string s containing just the characters "
            "'(', ')', '{', '}', '[' and ']', determine if the input "
            "string is valid. An input string is valid if every opening "
            "bracket is closed by the same type of bracket and in the "
            "correct order."
        ),
        "examples": [
            {
                "input": 's = "()"',
                "output": "true",
                "explanation": "The opening bracket is closed by the matching bracket."
            },
            {
                "input": 's = "()[]{}"',
                "output": "true",
                "explanation": "All brackets are correctly matched."
            },
            {
                "input": 's = "(]"',
                "output": "false",
                "explanation": "The closing bracket does not match the opening bracket."
            }
        ],
        "constraints": [
            "1 <= s.length <= 10^4",
            "s consists of parentheses only: '()[]{}'."
        ],
        "test_cases": [
            {"args": ["()"], "expected": True},
            {"args": ["()[]{}"], "expected": True},
            {"args": ["(]"], "expected": False},
            {"args": ["([)]"], "expected": False},
        ],
    },
    {
        "question_id": 704,
        "title": "Binary Search",
        "difficulty": "Easy",
        "method_name": "search",
        "description": (
            "Given an array of integers nums sorted in ascending order "
            "and an integer target, write a function to search target "
            "in nums. If target exists, return its index. Otherwise, "
            "return -1. You must write an algorithm with O(log n) runtime."
        ),
        "examples": [
            {
                "input": "nums = [-1, 0, 3, 5, 9, 12], target = 9",
                "output": "4",
                "explanation": "9 exists in nums and its index is 4."
            },
            {
                "input": "nums = [-1, 0, 3, 5, 9, 12], target = 2",
                "output": "-1",
                "explanation": "2 does not exist in nums."
            }
        ],
        "constraints": [
            "1 <= nums.length <= 10^4",
            "-10^4 <= nums[i], target <= 10^4",
            "All integers in nums are unique.",
            "nums is sorted in ascending order."
        ],
        "test_cases": [
            {"args": [[-1, 0, 3, 5, 9, 12], 9], "expected": 4},
            {"args": [[-1, 0, 3, 5, 9, 12], 2], "expected": -1},
            {"args": [[5], 5], "expected": 0},
        ],
    },
    {
        "question_id": 53,
        "title": "Maximum Subarray",
        "difficulty": "Medium",
        "method_name": "maxSubArray",
        "description": (
            "Given an integer array nums, find the subarray with the "
            "largest sum, and return its sum. A subarray is a contiguous "
            "non-empty sequence of elements within an array."
        ),
        "examples": [
            {
                "input": "nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4]",
                "output": "6",
                "explanation": "The subarray [4, -1, 2, 1] has the largest sum: 6."
            },
            {
                "input": "nums = [1]",
                "output": "1",
                "explanation": "The only element is the maximum subarray."
            },
            {
                "input": "nums = [5, 4, -1, 7, 8]",
                "output": "23",
                "explanation": "The entire array has a sum of 23."
            }
        ],
        "constraints": [
            "1 <= nums.length <= 10^5",
            "-10^4 <= nums[i] <= 10^4"
        ],
        "test_cases": [
            {"args": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6},
            {"args": [[1]], "expected": 1},
            {"args": [[5, 4, -1, 7, 8]], "expected": 23},
            {"args": [[-3, -2, -5]], "expected": -2},
        ],
    },
    {
        "question_id": 70,
        "title": "Climbing Stairs",
        "difficulty": "Easy",
        "method_name": "climbStairs",
        "description": (
            "You are climbing a staircase. It takes n steps to reach "
            "the top. Each time you can either climb 1 or 2 steps. "
            "In how many distinct ways can you climb to the top?"
        ),
        "examples": [
            {
                "input": "n = 2",
                "output": "2",
                "explanation": "There are two ways: 1+1 or 2."
            },
            {
                "input": "n = 3",
                "output": "3",
                "explanation": "There are three ways: 1+1+1, 1+2, or 2+1."
            }
        ],
        "constraints": [
            "1 <= n <= 45"
        ],
        "test_cases": [
            {"args": [2], "expected": 2},
            {"args": [3], "expected": 3},
            {"args": [5], "expected": 8},
            {"args": [1], "expected": 1},
        ],
    },
]


def get_all_questions():
    """Return public question information. Never expose hidden test cases."""
    return [
        {
            "question_id": q["question_id"],
            "title": q["title"],
            "difficulty": q["difficulty"],
            "method_name": q["method_name"],
            "description": q["description"],
            "examples": q["examples"],
            "constraints": q["constraints"],
        }
        for q in QUESTION_BANK
    ]


def get_test_cases(question_id):
    """Return private test cases for server-side evaluation only."""
    for question in QUESTION_BANK:
        if question["question_id"] == question_id:
            return question["test_cases"]

    raise ValueError(f"No verified test cases for question ID: {question_id}")
