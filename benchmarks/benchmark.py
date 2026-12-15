# Python 性能对比基准脚本
# 与 benchmark.lyt 中的算法、输入规模完全一致


def count_primes(limit):
    count = 0
    n = 2
    while n <= limit:
        is_prime = True
        d = 2
        while d * d <= n:
            if n % d == 0:
                is_prime = False
                break
            d = d + 1
        if is_prime:
            count = count + 1
        n = n + 1
    return count


def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def bubble_sort(source):
    a = []
    for x in source:
        a.append(x)
    n = len(a)
    i = 0
    while i < n:
        j = 0
        while j < n - 1 - i:
            if a[j] > a[j + 1]:
                tmp = a[j]
                a[j] = a[j + 1]
                a[j + 1] = tmp
            j = j + 1
        i = i + 1
    return a


def function_sum(values):
    total = 0
    for value in values:
        total = total + value
    return total


def main():
    primes = count_primes(20000)
    fib_value = fib(21)

    data = []
    seed = 12345
    k = 0
    while k < 300:
        seed = (seed * 1103515245 + 12345) % 2147483648
        data.append(seed % 10000)
        k = k + 1
    sorted_data = bubble_sort(data)

    print("primes =", primes)
    print("fib =", fib_value)
    print("sorted_first =", sorted_data[0])
    print("sorted_last =", sorted_data[len(sorted_data) - 1])
    print("sorted_sum =", function_sum(sorted_data))


if __name__ == "__main__":
    main()
