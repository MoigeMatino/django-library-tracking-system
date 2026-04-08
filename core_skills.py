import random
# rand_list =
random_list = [random.randint(1,100) for _ in range(1,21)]

# list_comprehension_below_10 =
below_ten = [num for num in random_list if num < 10]

# filter_numebers_below_ten_using_filter =
below_ten_using_filter = list(filter(lambda num: num < 10, random_list))