
from src.code_runner import run_python_solution

code = """
class Solution:
    def twoSum(self, nums, target):
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    return [i, j]
"""

test_cases = [
    {
        "args": [[2, 7, 11, 15], 9],
        "expected": [0, 1]
    },
    {
        "args": [[3, 2, 4], 6],
        "expected": [1, 2]
    },
    {
        "args": [[3, 3], 6],
        "expected": [0, 1]
    }
]

result = run_python_solution(
    code=code,
    method_name="twoSum",
    test_cases=test_cases
)

print(result)
