# 스트리밍 알고리즘 정확도·메모리 트레이드오프

MovieLens 1M의 전체 평점 스트림을 대상으로 Bloom Filter와 Count-Min Sketch를 직접 구현하고 비교한다.

## 실행

Python 3.11 이상. 실험 코드는 표준 라이브러리만 사용한다.

```bash
python experiment.py --check
python experiment.py
```

첫 실행 시 MovieLens 1M ZIP을 원본 제공 서버에서 내려받는다. 이미 내려받은 ZIP은 `data/ml-1m.zip`에 두면 된다.
데이터는 `ratings.dat`에서 한 줄씩 읽으며 MovieID를 키로 사용한다. 순서는 원본 파일 순서이며 시간순 재정렬은 하지 않는다.

## 실험

- 입력: 1,000,209개 평점 이벤트, 영화별 포함 여부와 빈도
- 정답: Python set 및 dictionary. 검증용 정답은 근사 구조 외부에 보관한다.
- Bloom Filter: 16,384~131,072 bits, k=1/3/6/12, 음성 질의 100,000개
- Count-Min Sketch: width=256/1024/4096, depth=1/3/5/8, 64-bit counters
- 설정별 시드 17/29/43, 실행 순서 고정 난수 셔플
- 시간: 구조 생성부터 파일 읽기·파싱·전체 업데이트까지, 3회 중앙값
- 메모리: sys.getsizeof 기반 도달 가능한 객체 크기, 객체 ID 중복 제거. RSS 또는 peak memory가 아니다.
- 결과: `results/results.json`, `results/runs.csv`

Bloom은 BLAKE2b 128-bit digest의 두 64-bit 값을 이용한 double hashing을 사용한다. 두 번째 값은 홀수로 만들어 2의 거듭제곱 비트 배열에서 주기를 확보한다.
CMS는 BLAKE2b 512-bit digest를 8개 64-bit 조각으로 나누어 행별 인덱스를 구한다. 행 수를 바꿔도 앞쪽 행의 해시가 동일하다.
오차 상한의 이론식은 독립 해시 가정에 따른 참고값이며 구현의 형식적 보장을 주장하지 않는다.

## 결과 지표

- Bloom FPR = FP / 100,000, 삽입된 모든 영화의 FN 검증
- CMS MAE = mean(estimate - true), MRE = mean((estimate - true) / true)
- CMS P95 상대오차: nearest-rank 95 percentile
- CMS weighted relative error = sum(estimate - true) / total events
- query_seconds: Bloom 음성 100,000건, CMS 관측된 전체 영화 질의 시간

## 데이터와 참고문헌

원본 데이터는 재배포하지 않는다. GroupLens의 이용 조건에 따라 원본 제공처에서 다운로드한다.

- [MovieLens 1M](https://grouplens.org/datasets/movielens/1m/)
- [데이터 설명 및 이용 조건](https://files.grouplens.org/datasets/movielens/ml-1m-README.txt)
- Harper & Konstan (2015). The MovieLens Datasets: History and Context. DOI: 10.1145/2827872.
- Kirsch & Mitzenmacher (2008). Less Hashing, Same Performance. DOI: 10.1002/rsa.20208.
- Cormode & Muthukrishnan (2005). An Improved Data Stream Summary: The Count-Min Sketch and Its Applications. DOI: 10.1016/j.jalgor.2003.12.001.
