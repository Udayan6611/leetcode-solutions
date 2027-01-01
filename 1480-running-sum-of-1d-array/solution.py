class Solution:
    def runningSum(self, nums: list[int]) -> list[int]:
        totals = 0
        result = []
        for num in nums:
            totals += num
            result.append(totals)
        return result