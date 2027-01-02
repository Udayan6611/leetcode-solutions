class Solution:
    def maximumWealth(self, accounts: list[list[int]]) -> int:
        max_wealth = max(sum(row) for row in accounts) 
        return max_wealth
                 