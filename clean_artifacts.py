#!/usr/bin/env python3
"""GitHub Actions 저장물 정리.  python3 clean_artifacts.py [--apply]      (기본은 목록만 보여 준다)
지우는 것:
  ck-ft<스택>-s<단계>      더 새 단계의 것이 있는 스택의 옛 단계 트리 저장. 스택마다 가장 새 단계는 남긴다.
  solve-ft<스택>-s<단계>-… 풀이가 끊겼을 때 이어 풀려고 둔 중간 저장. 그 실행이 끝났고 같은 단계(또는 더 새 단계)의 ck 가 있으면 쓸 일이 없다.
모르는 이름은 건드리지 않는다."""
import json, os, re, subprocess, sys
REPO = os.environ.get('GITHUB_REPOSITORY', 'jiyul-git/T2-calculator')

def api(path, *a):
    r = subprocess.run(['gh', 'api', *a, 'repos/%s/%s' % (REPO, path)], capture_output=True, text=True)
    if r.returncode: raise RuntimeError('%s: %s' % (path, r.stderr.strip()[:200]))
    return r.stdout

def pick(arts, done):
    """지울 것 목록. arts = [{id,name,size_in_bytes,expired}], done(run_id) = 그 실행이 끝났나."""
    ck, out = {}, []
    arts = [a for a in arts if not a['expired']]
    for a in arts:
        m = re.fullmatch(r'ck-ft([a-z]*\d+)-s(\d+)', a['name'])
        if m: ck.setdefault(m[1], []).append((int(m[2]), a))
    for s, L in ck.items():
        top = max(k for k, _ in L)
        out += [a for k, a in L if k < top]
    for a in arts:
        m = re.fullmatch(r'solve-ft([a-z]*\d+)-s(\d+)-.*-(\d{6,})-step\d+', a['name'])
        if m and m[1] in ck and max(k for k, _ in ck[m[1]]) >= int(m[2]) and done(m[3]): out.append(a)
    return out

def main():
    arts, p = [], 1
    while True:
        L = json.loads(api('actions/artifacts?per_page=100&page=%d' % p))['artifacts']
        arts += L; p += 1
        if len(L) < 100: break
    memo = {}
    def done(r):
        if r not in memo:
            try: memo[r] = json.loads(api('actions/runs/' + r))['status'] == 'completed'
            except RuntimeError: memo[r] = False        # 모르면 남긴다
        return memo[r]
    D = pick(arts, done); gone = {a['id'] for a in D}; g = lambda L: sum(a['size_in_bytes'] for a in L) / 1e9
    for a in sorted(D, key=lambda a: -a['size_in_bytes']):
        if a['size_in_bytes'] > 1e8: print('  %.2fGB %s' % (a['size_in_bytes'] / 1e9, a['name']))
    keep = [a for a in arts if not a['expired'] and a['id'] not in gone]
    print('%s %d개 %.1fGB, 남는 것 %d개 %.1fGB' % ('지움' if '--apply' in sys.argv else '지울 수 있는 것', len(D), g(D), len(keep), g(keep)))
    for a in sorted(keep, key=lambda a: -a['size_in_bytes']):
        if a['size_in_bytes'] > 1e8: print('  남김 %.2fGB %s' % (a['size_in_bytes'] / 1e9, a['name']))
    if '--apply' in sys.argv:
        for a in D: api('actions/artifacts/%d' % a['id'], '-X', 'DELETE')

if __name__ == '__main__': main()
