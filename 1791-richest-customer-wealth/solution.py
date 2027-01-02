class Solution:
    def maximumWealth(self, accounts: list[list[int]]) -> int:
        max_wealth=0
        for row in accounts:
            totals = 0
            for num in row:
                totals += num
            if max_wealth < totals:
                max_wealth = totals
        return max_wealth
                 