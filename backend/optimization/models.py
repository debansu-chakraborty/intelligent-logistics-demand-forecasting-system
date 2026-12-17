class Warehouse:

    def __init__(self, name, stock, demand):

        self.name = name
        self.stock = stock
        self.demand = demand

    def extra_stock(self):
        return max(0, self.stock - self.demand)

    def shortage(self):
        return max(0, self.demand - self.stock)