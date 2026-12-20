"""Rank exclusive CMake time in a separate, untimed configuration."""
from collections import Counter
import json
import sys


def report(events):
    stack = []
    elapsed = Counter()
    jobs = []
    for event in events:
        if event['ph'] == 'B':
            stack.append([event, 0])
        elif event['ph'] == 'E':
            start, children = stack.pop()
            total = float(event['ts'] - start['ts']) / 1e3
            if stack:
                stack[-1][1] += total
            command = start['name']
            source = start.get('args', {}).get('location', '').split('/')[-1]
            args = start.get('args', {}).get('functionArgs', '')
            cost = total - children
            elapsed[(command, source.split(':')[0])] += cost
            if cost > 4.0:
                jobs.append((cost, command, source, str(args)[:135]))
    print('Major CMake costs in milliseconds (untimed)')
    for (cmd, src), total in elapsed.most_common(18):
        print(f"{total:7.1f}", cmd, src)
    for cost, cmd, src, args in sorted(jobs, reverse=True)[:20]:
        print(f"{cost:7.1f}", cmd, src, args)


if __name__ == '__main__':
    with open(sys.argv[1]) as stream:
        report(json.load(stream))
