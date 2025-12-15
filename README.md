# Scouterlab V2 - PDF AI 챗봇

Scouterlab V2는 사용자가 PDF 문서를 업로드하고 대화형 인터페이스를 통해 문서 내용에 대해 질문할 수 있는 지능형 문서 분석 플랫폼입니다. 최신 웹 기술과 고급 RAG (Retrieval-Augmented Generation) 기술을 기반으로 구축되었으며, 로컬 LLM을 활용하여 개인정보 보호와 성능을 보장합니다.

## 📸 앱 미리보기

### 메인 화면 & 모델 선택
<!-- 메인 화면과 모델 선택 기능을 보여줍니다 -->
````carousel
![메인 화면](assets/home_page.png)
<!-- slide -->
![모델 선택](assets/model_selection.png)
````

### 채팅 인터페이스 (질문 및 답변)
<!-- 채팅 흐름을 보여줍니다: 입력 -> 질문 -> 답변 -->
````carousel
![채팅 입력](assets/chat_prompt.png)
<!-- slide -->
![질문 전송](assets/chat_question.png)
<!-- slide -->
![분석 중](assets/chat_analysis.png)
<!-- slide -->
![AI 답변](assets/chat_answer.png)
````

## 🚀 주요 기능

- **PDF 분석**: 다양한 청킹 전략(빠름, 균형, 정밀)을 사용하여 PDF 문서를 업로드하고 처리합니다.
- **대화형 채팅**: 자연어를 사용하여 문서와 대화할 수 있습니다.
- **로컬 AI**: Ollama를 사용하여 로컬 LLM(Llama 3, Mistral, Qwen 등)을 추론하여 데이터 프라이버시를 보장합니다.
- **벡터 검색**: FAISS(Facebook AI Similarity Search)를 사용하여 빠르고 정확한 정보 검색을 제공합니다.
- **실시간 응답 스트리밍**: AI 응답을 실시간으로 스트리밍하여 부드러운 사용자 경험을 제공합니다.

## 🛠️ 아키텍처 및 기술 스택

이 프로젝트는 현대적인 마이크로서비스 영감 아키텍처를 따릅니다.

### Frontend (프론트엔드)
- **프레임워크**: [Next.js 16](https://nextjs.org/) (App Router)
- **스타일링**: [Tailwind CSS](https://tailwindcss.com/)
- **상태 관리**: [Zustand](https://github.com/pmndrs/zustand)
- **언어**: TypeScript

### Backend (백엔드)
- **프레임워크**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **AI/LLM**: [LangChain](https://www.langchain.com/) + [Ollama](https://ollama.com/)
- **벡터 스토어**: [FAISS](https://github.com/facebookresearch/faiss) (CPU)
- **캐싱/세션**: [Redis](https://redis.io/)
- **웹소켓**: 실시간 채팅 통신 지원.

## 📂 프로젝트 구조

```bash
scouterlab-v2/
├── backend/                # FastAPI 백엔드 애플리케이션
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/         # API 라우트 (chat, files, health, models)
│   │   ├── core/           # 설정 및 구성
│   │   ├── models/         # Pydantic 데이터 모델
│   │   ├── services/       # 비즈니스 로직 (PDF 처리, 벡터 스토어, 채팅)
│   │   └── main.py         # 애플리케이션 진입점
│   ├── uploads/            # 업로드된 파일 임시 저장소
│   └── requirements.txt    # Python 의존성
├── frontend/               # Next.js 프론트엔드 애플리케이션
│   ├── src/
│   │   ├── app/            # Next.js App Router 페이지
│   │   ├── components/     # React 컴포넌트
│   │   ├── lib/            # 유틸리티 및 API 클라이언트
│   │   └── types/          # TypeScript 타입 정의
│   └── package.json        # Node.js 의존성
└── docker-compose.dev.yml  # 개발용 Docker Compose 설정
```

## 🏁 시작하기

### 수동 설치 및 실행

개별 서비스를 따로 실행하고 싶다면 다음 절차를 따르세요.

**Backend**:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows의 경우: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

**Frontend**:
```bash
cd frontend
npm install
npm run dev
```

## ⚠️ 환경 설정

환경 변수가 올바르게 설정되었는지 확인하세요.
- **Backend**: `.env` 파일에서 `OLLAMA_BASE_URL`이 실행 중인 Ollama 인스턴스를 가리키도록 설정하세요. (Docker 기본값: `http://host.docker.internal:11434`)
- **Frontend**: API URL은 `NEXT_PUBLIC_API_URL`을 통해 설정됩니다. (기본값: `http://localhost:8000`)
