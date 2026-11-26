# Colab — 공통 v2

자료실의 smartfarm_joint_v2_team.zip을 다운로드하고 역할별 joint_ids/notebooks/A~D_start.ipynb를 Colab에서 연다. ZIP은 압축된 채 업로드한다. 첫 셀이 경로 검사를 한 뒤 압축을 풀고, 다음 셀에서 의존성 설치·자료 검사·본학습·실행 폴더 압축을 수행한다. 기본 CPU로 실행 가능하며 본학습 시간은 Colab 환경에 따라 달라진다. 이번 점검은 로컬 동일 소스의 학습·저장/복원·연결 확인이며 Colab 서비스에서 직접 전체 실행한 것은 아니다.

--smoke는 실행 점검용이다. 실제 인계에는 SMOKE_CHECK=False를 사용하고 model_validation만 보고 설정을 고른다. 최종 test/Farm을 개인 개발에 열어 보지 않는다. GPU는 필수가 아니며 현재 기초 MLP 코드는 CPU 기준이다. 결과 ZIP 전체와 설정 선택 이유를 B/D에게 전달한다.
