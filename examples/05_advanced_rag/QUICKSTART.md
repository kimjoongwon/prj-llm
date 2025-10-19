# 빠른 시작 가이드

## 학습된 study.py를 단계별로 나눴습니다!

### 📁 파일 구조

```
05_advanced_rag/
├── README.md                    # 전체 학습 가이드
├── QUICKSTART.md                # 이 파일
├── workflow_diagram.md          # 워크플로우 다이어그램
├── step1_basic_setup.py         # ✅ 완성 - 문서 로딩 및 벡터 인덱스
├── step2_vector_search.py       # TODO
├── step3_graph_rag.py           # TODO
├── step4_hybrid_search.py       # TODO
├── step5_agentic_rag.py         # TODO
└── step6_full_integration.py    # TODO (원본 study.py 정리 버전)
```

### 🚀 바로 시작하기

```bash
# 1단계 실행
cd examples/05_advanced_rag
python step1_basic_setup.py

# 2단계 실행 (작성 예정)
# python step2_vector_search.py
```

### 📚 학습 순서

1. **Step 1** (30분) - 완성 ✅
   - 문서 로딩, 청킹, FAISS 인덱스 구축
   - 실행하면 자세한 설명과 함께 진행 상황 출력

2. **원본 study.py** 참고
   - 전체 통합 시스템 코드
   - Step 2-6은 이를 기반으로 단계별로 분리 예정

3. **workflow_diagram.md** ✅
   - 전체 워크플로우 시각화
   - 각 노드 설명 및 데이터 흐름

### 💡 다음 작업

Step 2-6 파일은 필요 시 추가로 생성할 수 있습니다.
당장 학습하려면:
- **Step 1**: step1_basic_setup.py 실행
- **전체 시스템**: src/app/langchain/study.py 참고
- **워크플로우 이해**: workflow_diagram.md 읽기
