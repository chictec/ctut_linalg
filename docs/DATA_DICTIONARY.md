# Từ điển dữ liệu (sinh tự động từ models)


## Tài khoản và phân quyền (`accounts`)


### `accounts_department` – Khoa/Bộ môn

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| code | CharField(20) | unique |
| name | CharField(160) |  |

### `accounts_major` – Ngành

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| department | ForeignKey → accounts.Department | FK on_delete=PROTECT |
| code | CharField(20) | unique |
| name | CharField(160) |  |

### `accounts_adminclass` – Lớp sinh hoạt

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| major | ForeignKey → accounts.Major | FK on_delete=PROTECT |
| code | CharField(30) | unique |
| cohort | CharField(10) |  |

### `accounts_user` – Người dùng

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| password | CharField(128) |  |
| last_login | DateTimeField | null |
| is_superuser | BooleanField |  |
| username | CharField(150) | unique |
| first_name | CharField(150) |  |
| last_name | CharField(150) |  |
| email | CharField(254) |  |
| is_staff | BooleanField |  |
| is_active | BooleanField |  |
| date_joined | DateTimeField |  |
| role | CharField(10) | index |
| is_researcher | BooleanField |  |

### `accounts_studentprofile` – Hồ sơ sinh viên

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | OneToOneField → accounts.User | unique, FK on_delete=CASCADE |
| student_code | CharField(20) | unique, null |
| admin_class | ForeignKey → accounts.AdminClass | null, FK on_delete=SET_NULL |

### `accounts_lecturerprofile` – Hồ sơ giảng viên

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | OneToOneField → accounts.User | unique, FK on_delete=CASCADE |
| staff_code | CharField(20) | unique, null |
| department | ForeignKey → accounts.Department | null, FK on_delete=SET_NULL |
| academic_title | CharField(40) |  |

## Học phần, lớp, chuẩn đầu ra (`courses`)


### `courses_course` – Học phần

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| code | CharField(20) | unique |
| name | CharField(200) |  |
| credits | PositiveSmallIntegerField |  |

### `courses_clo` – Chuẩn đầu ra (CLO)

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| course | ForeignKey → courses.Course | FK on_delete=CASCADE |
| code | CharField(10) |  |
| description | TextField |  |
| domain | CharField(40) |  |
| bloom_level | PositiveSmallIntegerField | null |

*Ràng buộc duy nhất:* (course, code)

### `courses_chapter` – Chương

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| course | ForeignKey → courses.Course | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| title | CharField(200) |  |

*Ràng buộc duy nhất:* (course, order)

### `courses_chapterclo` – chapter clo

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| chapter | ForeignKey → courses.Chapter | FK on_delete=CASCADE |
| clo | ForeignKey → courses.CLO | FK on_delete=CASCADE |
| level | CharField(1) |  |

*Ràng buộc duy nhất:* (chapter, clo)

### `courses_topic` – Chủ đề

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| chapter | ForeignKey → courses.Chapter | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| title | CharField(200) |  |

*Ràng buộc duy nhất:* (chapter, order)

### `courses_lesson` – Bài học

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| topic | ForeignKey → courses.Topic | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| title | CharField(200) |  |
| summary | TextField |  |
| status | CharField(10) |  |
| created_by | ForeignKey → accounts.User | FK on_delete=PROTECT |
| created_at | DateTimeField |  |

*Ràng buộc duy nhất:* (topic, order)

### `courses_semester` – Học kỳ

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| code | CharField(20) | unique |
| name | CharField(80) |  |
| start_date | DateField | null |
| end_date | DateField | null |
| is_current | BooleanField |  |

### `courses_classsection` – Lớp học phần

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| course | ForeignKey → courses.Course | FK on_delete=PROTECT |
| semester | ForeignKey → courses.Semester | FK on_delete=PROTECT |
| code | CharField(30) | unique |
| lecturer | ForeignKey → accounts.User | FK on_delete=PROTECT |
| is_active | BooleanField |  |

### `courses_enrollment` – Đăng ký lớp

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| section | ForeignKey → courses.ClassSection | FK on_delete=CASCADE |
| student | ForeignKey → accounts.User | FK on_delete=CASCADE |
| joined_at | DateTimeField |  |

*Ràng buộc duy nhất:* (section, student)

## Kho học liệu số (`library`)


### `library_resource` – Học liệu

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| title | CharField(255) |  |
| kind | CharField(10) |  |
| file | FileField(100) |  |
| url | CharField(200) |  |
| body | TextField |  |
| description | TextField |  |
| status | CharField(10) | index |
| uploaded_by | ForeignKey → accounts.User | FK on_delete=PROTECT |
| approved_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |

### `library_resourcetopic` – resource topic

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| resource | ForeignKey → library.Resource | FK on_delete=CASCADE |
| topic | ForeignKey → courses.Topic | FK on_delete=CASCADE |

*Ràng buộc duy nhất:* (resource, topic)

### `library_lessonresource` – lesson resource

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| lesson | ForeignKey → courses.Lesson | FK on_delete=CASCADE |
| resource | ForeignKey → library.Resource | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |

*Ràng buộc duy nhất:* (lesson, resource)

### `library_resourceview` – resource view

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| resource | ForeignKey → library.Resource | FK on_delete=CASCADE |
| user | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| viewed_at | DateTimeField | index |

### `library_knowledgedocument` – knowledge document

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| resource | ForeignKey → library.Resource | null, FK on_delete=SET_NULL |
| title | CharField(255) |  |
| content_hash | CharField(64) | index |
| status | CharField(8) |  |
| created_at | DateTimeField |  |

### `library_knowledgechunk` – knowledge chunk

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| document | ForeignKey → library.KnowledgeDocument | FK on_delete=CASCADE |
| order | PositiveIntegerField |  |
| text | TextField |  |
| token_count | PositiveIntegerField |  |

*Ràng buộc duy nhất:* (document, order)

### `library_embedding` – embedding

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| chunk | ForeignKey → library.KnowledgeChunk | FK on_delete=CASCADE |
| model_name | CharField(80) |  |
| dimension | PositiveIntegerField |  |
| vector | JSONField |  |
| created_at | DateTimeField |  |

*Ràng buộc duy nhất:* (chunk, model_name)

## Ngân hàng câu hỏi và đánh giá (`assessment`)


### `assessment_questionbank` – Ngân hàng câu hỏi

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| course | ForeignKey → courses.Course | FK on_delete=CASCADE |
| name | CharField(200) |  |
| owner | ForeignKey → accounts.User | FK on_delete=PROTECT |
| description | TextField |  |

*Ràng buộc duy nhất:* (course, name)

### `assessment_question` – Câu hỏi

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| bank | ForeignKey → assessment.QuestionBank | null, FK on_delete=SET_NULL |
| topic | ForeignKey → courses.Topic | FK on_delete=PROTECT |
| clo | ForeignKey → courses.CLO | null, FK on_delete=SET_NULL |
| kind | CharField(12) |  |
| bloom_level | PositiveSmallIntegerField |  |
| difficulty | PositiveSmallIntegerField |  |
| stem | TextField |  |
| explanation | TextField |  |
| solver_type | CharField(20) |  |
| solver_input | JSONField | null |
| answer_key | JSONField | null |
| source | CharField(10) |  |
| status | CharField(10) | index |
| created_by | ForeignKey → accounts.User | FK on_delete=PROTECT |
| reviewed_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| created_at | DateTimeField |  |

### `assessment_questionoption` – question option

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| question | ForeignKey → assessment.Question | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| text | TextField |  |
| is_correct | BooleanField |  |

### `assessment_lessonquestion` – lesson question

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| lesson | ForeignKey → courses.Lesson | FK on_delete=CASCADE |
| question | ForeignKey → assessment.Question | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |

*Ràng buộc duy nhất:* (lesson, question)

### `assessment_assessment` – Bài kiểm tra

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| section | ForeignKey → courses.ClassSection | null, FK on_delete=CASCADE |
| title | CharField(200) |  |
| purpose | CharField(10) |  |
| opens_at | DateTimeField | null |
| closes_at | DateTimeField | null |
| time_limit_min | PositiveSmallIntegerField | null |
| max_attempts | PositiveSmallIntegerField |  |
| allow_hints | BooleanField |  |
| allow_ai | BooleanField |  |
| is_published | BooleanField |  |
| created_by | ForeignKey → accounts.User | FK on_delete=PROTECT |

### `assessment_assessmentquestion` – assessment question

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| assessment | ForeignKey → assessment.Assessment | FK on_delete=CASCADE |
| question | ForeignKey → assessment.Question | FK on_delete=PROTECT |
| order | PositiveSmallIntegerField |  |
| points | DecimalField(5,2) |  |

*Ràng buộc duy nhất:* (assessment, question)

### `assessment_attempt` – attempt

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| assessment | ForeignKey → assessment.Assessment | FK on_delete=CASCADE |
| student | ForeignKey → accounts.User | FK on_delete=CASCADE |
| attempt_no | PositiveSmallIntegerField |  |
| started_at | DateTimeField |  |
| submitted_at | DateTimeField | null |
| duration_s | PositiveIntegerField | null |
| score | DecimalField(6,2) | null |
| max_score | DecimalField(6,2) | null |

*Ràng buộc duy nhất:* (assessment, student, attempt_no)

### `assessment_studentanswer` – student answer

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| attempt | ForeignKey → assessment.Attempt | FK on_delete=CASCADE |
| question | ForeignKey → assessment.Question | FK on_delete=PROTECT |
| option | ForeignKey → assessment.QuestionOption | null, FK on_delete=SET_NULL |
| answer_text | TextField |  |
| answer_data | JSONField | null |
| is_correct | BooleanField | null |
| score | DecimalField(5,2) | null |
| time_spent_s | PositiveIntegerField | null |
| hints_used | PositiveSmallIntegerField |  |
| used_ai | BooleanField |  |

*Ràng buộc duy nhất:* (attempt, question)

## Module 1 – Giải toán từng bước (`solver`)


### `solver_problemtype` – Dạng bài

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| code | CharField(20) | unique |
| name | CharField(120) |  |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| is_active | BooleanField |  |

### `solver_problem` – problem

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| problem_type | ForeignKey → solver.ProblemType | FK on_delete=PROTECT |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| question | ForeignKey → assessment.Question | null, FK on_delete=SET_NULL |
| created_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| input_data | JSONField |  |
| input_hash | CharField(64) | index |
| source | CharField(14) |  |
| created_at | DateTimeField |  |

### `solver_solution` – solution

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| problem | ForeignKey → solver.Problem | FK on_delete=CASCADE |
| user | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| method | CharField(20) |  |
| engine_version | CharField(20) |  |
| answer_latex | TextField |  |
| answer_text | TextField |  |
| problem_latex | TextField |  |
| verified | BooleanField |  |
| n_steps | PositiveIntegerField |  |
| duration_ms | PositiveIntegerField |  |
| is_saved | BooleanField |  |
| note | CharField(255) |  |
| created_at | DateTimeField | index |

### `solver_solutionstep` – solution step

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| solution | ForeignKey → solver.Solution | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| title | CharField(200) |  |
| operation_latex | TextField |  |
| expr_before | TextField |  |
| expr_after | TextField |  |
| explanation | TextField |  |
| latex | JSONField |  |
| verification_status | CharField(10) |  |
| generated_by | CharField(10) |  |

*Ràng buộc duy nhất:* (solution, order)

### `solver_solutionverification` – solution verification

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| solution | ForeignKey → solver.Solution | FK on_delete=CASCADE |
| check_name | CharField(200) |  |
| passed | BooleanField |  |
| detail | CharField(255) |  |

### `solver_solvelog` – Nhật ký giải toán

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField | index |
| problem_type | CharField(32) |  |
| method | CharField(16) |  |
| ok | BooleanField |  |
| verified | BooleanField |  |
| n_steps | PositiveIntegerField |  |
| duration_ms | PositiveIntegerField |  |
| embed | BooleanField |  |
| user | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |

## Module 2 – Trực quan hóa (`visualization`)


### `visualization_viztemplate` – Mẫu trực quan hóa

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| slug | SlugField(50) | unique |
| title | CharField(200) |  |
| kind | CharField(12) |  |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| param_schema | JSONField |  |
| default_params | JSONField |  |
| is_active | BooleanField |  |

### `visualization_visualization` – visualization

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| template | ForeignKey → visualization.VizTemplate | null, FK on_delete=SET_NULL |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| visualization_type | CharField(12) |  |
| input_data | JSONField |  |
| parameters | JSONField |  |
| library | CharField(10) |  |
| output_file | FileField(100) |  |
| output_url | CharField(200) |  |
| is_saved | BooleanField |  |
| created_at | DateTimeField | index |

### `visualization_vizsession` – viz session

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| template | ForeignKey → visualization.VizTemplate | FK on_delete=CASCADE |
| user | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| params | JSONField |  |
| n_interactions | PositiveIntegerField |  |
| duration_s | PositiveIntegerField |  |
| created_at | DateTimeField | index |

## Module 3 – Trợ lý AI (`tutor`)


### `tutor_conversation` – conversation

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey → accounts.User | FK on_delete=CASCADE |
| section | ForeignKey → courses.ClassSection | null, FK on_delete=SET_NULL |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| mode | CharField(8) |  |
| created_at | DateTimeField | index |

### `tutor_message` – message

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| conversation | ForeignKey → tutor.Conversation | FK on_delete=CASCADE |
| role | CharField(10) |  |
| origin | CharField(10) |  |
| content | TextField |  |
| verified | BooleanField | null |
| solution | ForeignKey → solver.Solution | null, FK on_delete=SET_NULL |
| hint_level | PositiveSmallIntegerField | null |
| created_at | DateTimeField |  |

### `tutor_messagesource` – message source

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| message | ForeignKey → tutor.Message | FK on_delete=CASCADE |
| chunk | ForeignKey → library.KnowledgeChunk | FK on_delete=CASCADE |
| score | FloatField | null |

### `tutor_airequest` – ai request

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| message | ForeignKey → tutor.Message | null, FK on_delete=SET_NULL |
| intent | CharField(18) |  |
| provider | CharField(40) |  |
| model | CharField(80) |  |
| tools_used | JSONField |  |
| prompt_tokens | PositiveIntegerField |  |
| completion_tokens | PositiveIntegerField |  |
| latency_ms | PositiveIntegerField |  |
| error | CharField(255) |  |
| created_at | DateTimeField | index |

### `tutor_messagefeedback` – message feedback

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| message | ForeignKey → tutor.Message | FK on_delete=CASCADE |
| user | ForeignKey → accounts.User | FK on_delete=CASCADE |
| helpful | BooleanField |  |
| comment | TextField |  |
| created_at | DateTimeField |  |

*Ràng buộc duy nhất:* (message, user)

## Phân tích học tập và cá nhân hóa (`analytics`)


### `analytics_learningactivity` – learning activity

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey → accounts.User | FK on_delete=CASCADE |
| activity_type | CharField(14) | index |
| section | ForeignKey → courses.ClassSection | null, FK on_delete=SET_NULL |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| lesson | ForeignKey → courses.Lesson | null, FK on_delete=SET_NULL |
| ref_type | CharField(30) |  |
| ref_id | CharField(40) |  |
| metadata | JSONField |  |
| created_at | DateTimeField | index |

### `analytics_topicprogress` – topic progress

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| student | ForeignKey → accounts.User | FK on_delete=CASCADE |
| topic | ForeignKey → courses.Topic | FK on_delete=CASCADE |
| mastery | FloatField |  |
| status | CharField(12) |  |
| n_attempts | PositiveIntegerField |  |
| n_correct | PositiveIntegerField |  |
| time_spent_s | PositiveIntegerField |  |
| last_activity_at | DateTimeField | null |
| updated_at | DateTimeField |  |

*Ràng buộc duy nhất:* (student, topic)

### `analytics_learningprofile` – learning profile

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| student | OneToOneField → accounts.User | unique, FK on_delete=CASCADE |
| goals | TextField |  |
| preferred_pace | CharField(20) |  |
| settings | JSONField |  |
| updated_at | DateTimeField |  |

### `analytics_recommendation` – recommendation

*Lớp dữ liệu: Học tập*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| student | ForeignKey → accounts.User | FK on_delete=CASCADE |
| kind | CharField(14) |  |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| resource | ForeignKey → library.Resource | null, FK on_delete=SET_NULL |
| reason | TextField |  |
| generated_by | CharField(6) |  |
| status | CharField(10) |  |
| created_at | DateTimeField |  |

## Thực nghiệm sư phạm và khảo sát (`research`)


### `research_experiment` – experiment

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| title | CharField(255) |  |
| course | ForeignKey → courses.Course | FK on_delete=PROTECT |
| semester | ForeignKey → courses.Semester | null, FK on_delete=PROTECT |
| design | TextField |  |
| status | CharField(10) |  |
| start_date | DateField | null |
| end_date | DateField | null |
| created_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |

### `research_experimentgroup` – experiment group

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| experiment | ForeignKey → research.Experiment | FK on_delete=CASCADE |
| name | CharField(80) |  |
| group_type | CharField(12) |  |
| section | ForeignKey → courses.ClassSection | null, FK on_delete=SET_NULL |
| description | TextField |  |

*Ràng buộc duy nhất:* (experiment, name)

### `research_experimentstudent` – experiment student

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| experiment | ForeignKey → research.Experiment | FK on_delete=CASCADE |
| group | ForeignKey → research.ExperimentGroup | FK on_delete=PROTECT |
| student | ForeignKey → accounts.User | FK on_delete=PROTECT |
| participant_code | CharField(20) | unique |
| consent_at | DateTimeField | null |
| consent_version | CharField(20) |  |
| withdrawn_at | DateTimeField | null |

*Ràng buộc duy nhất:* (experiment, student)

### `research_experimenttest` – experiment test

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| experiment | ForeignKey → research.Experiment | FK on_delete=CASCADE |
| test_type | CharField(10) |  |
| title | CharField(200) |  |
| assessment | ForeignKey → assessment.Assessment | null, FK on_delete=SET_NULL |
| survey | ForeignKey → research.Survey | null, FK on_delete=SET_NULL |
| scheduled_at | DateTimeField | null |

### `research_testresult` – test result

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| experiment_test | ForeignKey → research.ExperimentTest | FK on_delete=CASCADE |
| participant | ForeignKey → research.ExperimentStudent | FK on_delete=CASCADE |
| attempt | ForeignKey → assessment.Attempt | null, FK on_delete=SET_NULL |
| score | DecimalField(5,2) |  |
| max_score | DecimalField(5,2) |  |
| source | CharField(10) |  |
| recorded_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| recorded_at | DateTimeField |  |

### `research_survey` – survey

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| experiment | ForeignKey → research.Experiment | null, FK on_delete=CASCADE |
| title | CharField(200) |  |
| kind | CharField(14) |  |
| version | CharField(20) |  |

### `research_surveyquestion` – survey question

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| survey | ForeignKey → research.Survey | FK on_delete=CASCADE |
| code | CharField(20) |  |
| order | PositiveSmallIntegerField |  |
| text | TextField |  |
| question_type | CharField(8) |  |
| construct | CharField(60) |  |
| required | BooleanField |  |
| reverse_scored | BooleanField |  |
| is_attention_check | BooleanField |  |
| expected_value | CharField(40) |  |

*Ràng buộc duy nhất:* (survey, code)

### `research_surveyoption` – survey option

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| question | ForeignKey → research.SurveyQuestion | FK on_delete=CASCADE |
| order | PositiveSmallIntegerField |  |
| label | CharField(255) |  |
| value | CharField(40) |  |

*Ràng buộc duy nhất:* (question, value)

### `research_surveyresponse` – survey response

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| survey | ForeignKey → research.Survey | FK on_delete=CASCADE |
| participant | ForeignKey → research.ExperimentStudent | null, FK on_delete=SET_NULL |
| class_code | CharField(30) |  |
| channel | CharField(6) |  |
| attention_passed | BooleanField | null |
| submitted_at | DateTimeField |  |

### `research_surveyanswer` – survey answer

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| response | ForeignKey → research.SurveyResponse | FK on_delete=CASCADE |
| question | ForeignKey → research.SurveyQuestion | FK on_delete=PROTECT |
| option | ForeignKey → research.SurveyOption | null, FK on_delete=PROTECT |
| value_text | TextField |  |
| value_num | FloatField | null |

### `research_feedback` – feedback

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey → accounts.User | FK on_delete=CASCADE |
| experiment | ForeignKey → research.Experiment | null, FK on_delete=SET_NULL |
| context | CharField(14) |  |
| rating | PositiveSmallIntegerField | null |
| comment | TextField |  |
| created_at | DateTimeField |  |

### `research_researchexport` – research export

*Lớp dữ liệu: Nghiên cứu*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| requested_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| experiment | ForeignKey → research.Experiment | null, FK on_delete=SET_NULL |
| dataset | CharField(14) |  |
| file_format | CharField(5) |  |
| filters | JSONField |  |
| row_count | PositiveIntegerField |  |
| file | FileField(100) |  |
| sha256 | CharField(64) |  |
| created_at | DateTimeField |  |

## Chuẩn hóa và chuyển giao (`standardization`)


### `standardization_standardprocess` – standard process

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| name | CharField(200) |  |
| version | CharField(20) |  |
| description | TextField |  |
| steps | JSONField |  |
| is_active | BooleanField |  |

### `standardization_standarddocument` – standard document

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| process | ForeignKey → standardization.StandardProcess | null, FK on_delete=SET_NULL |
| title | CharField(255) |  |
| kind | CharField(8) |  |
| version | CharField(20) |  |
| file | FileField(100) |  |
| uploaded_by | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| created_at | DateTimeField |  |

### `standardization_teachingscenario` – teaching scenario

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| course | ForeignKey → courses.Course | FK on_delete=CASCADE |
| topic | ForeignKey → courses.Topic | null, FK on_delete=SET_NULL |
| title | CharField(200) |  |
| phase | CharField(8) |  |
| objectives | TextField |  |
| activities | JSONField |  |
| duration_min | PositiveSmallIntegerField | null |
| author | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| version | CharField(20) |  |

### `standardization_implementationguideline` – implementation guideline

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| process | ForeignKey → standardization.StandardProcess | null, FK on_delete=SET_NULL |
| audience | CharField(8) |  |
| title | CharField(200) |  |
| content | TextField |  |
| version | CharField(20) |  |

## Dùng chung (`core`)


### `core_auditlog` – audit log

*Lớp dữ liệu: Vận hành*

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| id | BigAutoField | PK |
| actor | ForeignKey → accounts.User | null, FK on_delete=SET_NULL |
| action | CharField(60) | index |
| target_type | CharField(60) |  |
| target_id | CharField(40) |  |
| detail | JSONField |  |
| created_at | DateTimeField | index |
