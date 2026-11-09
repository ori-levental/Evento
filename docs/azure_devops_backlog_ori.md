# פירוק Backlog מלא ל-Azure DevOps – חלק 1 (אורי לבנטל)

מסמך זה מכיל את הפירוק המלא (**Epic → Features → User Stories + Acceptance Criteria → Tasks**) עבור שלושת ה-EPICs שבאחריות **סטודנט 1 (אורי לבנטל – 314853771)**, בהתאמה מלאה למסמך הייזום, ל-User Scenarios, ולקוד שנבנה בפרויקט.

---

## EPIC 1: User Accounts (ניהול חשבונות משתמשים ואבטחה)
**תיאור ה-EPIC:**
מערכת הרשמה, אימות זהות באמצעות אימייל וסיסמה, הצפנה חד-כיוונית של סיסמאות, שחזור סיסמה באמצעות קוד חד-פעמי למייל, עדכון ישיר של שם פרטי ושם משפחה, ושינוי מאובטח דו-שלבי של אימייל או סיסמה באישור קוד שנשלח למייל.

---

### Feature 1.1: User Registration & One-Way Password Encryption (הרשמת משתמשים והצפנת סיסמאות)

#### User Story 1.1.1: הרשמת מארגן חדש למערכת
- **As an** Event Organizer,
- **I want to** register an account using my first name, last name, email address, and a strong password entered twice,
- **So that** I can create a personal and secure account in Evento.

**Acceptance Criteria:**
1. טופס ההרשמה מחייב הזנת: שם פרטי (`first_name`), שם משפחה (`last_name`), כתובת אימייל תקינה (`email`), סיסמה (`password`) ואימות סיסמה (`confirm_password`).
2. המערכת אוכפת מדיניות סיסמה חזקה: לפחות 8 תווים, לפחות אות גדולה אחת באנגלית (`A-Z`), לפחות ספרה אחת (`0-9`), לפחות תו מיוחד אחד (`!@#$%^&*`), והתאמה מלאה בין שני שדות הסיסמה.
3. לא ניתן להירשם עם כתובת אימייל שכבר קיימת במערכת (מוחזרת שגיאת כפילות ברורה).
4. הסיסמה לעולם אינה נשמרת כטקסט גלוי (Plain-text), אלא מוצפנת בהצפנה חד-כיוונית (`PBKDF2-HMAC-SHA256`) בשילוב `Salt` אקראי ייחודי לכל משתמש.

**Technical Tasks:**
- `Task 1.1.1.1:` הגדרת מודל הנתונים `User` וטבלת `users` ב-SQLite (`modules/user_accounts/models.py`, `modules/user_accounts/repository.py`).
- `Task 1.1.1.2:` פיתוח מנגנון הצפנה חד-כיוונית `hash_secret` ו-`verify_secret` עם `Salt` קריפטוגרפי (`modules/user_accounts/security.py`).
- `Task 1.1.1.3:` מימוש וולידציית שדות הרשמה וחוזק סיסמה (`modules/user_accounts/validators.py`).
- `Task 1.1.1.4:` פיתוח שירות `register_user` ונתיב `POST /api/auth/register` (`modules/user_accounts/service.py`, `modules/user_accounts/web_server.py`).
- `Task 1.1.1.5:` בניית מסך הרשמה ב-Frontend כולל בדיקת חוקי סיסמה בזמן אמת (`modules/user_accounts/frontend/index.html`, `modules/user_accounts/frontend/app.js`) וכתיבת Unit Tests (`tests/test_user_accounts.py`).

---

### Feature 1.2: User Login, Session Management & Logout (התחברות, ניהול סשן והתנתקות)

#### User Story 1.2.1: התחברות למערכת באמצעות אימייל וסיסמה
- **As a** registered Event Organizer,
- **I want to** log into the system using my email address and password,
- **So that** I can access my account and manage my events securely.

**Acceptance Criteria:**
1. המשתמש מזין אימייל וסיסמה; המערכת מאמתת את הסיסמה מול ה-Hash החד-כיווני השמור במסד הנתונים.
2. בהתחברות מוצלחת נוצר `UserSession` עם `session_token` קריפטוגרפי ותאריך תפוגה.
3. בהזנת אימייל לא קיים או סיסמה שגויה מוחזרת הודעת שגיאה אחידה ("אימייל או סיסמה שגויים").

**Technical Tasks:**
- `Task 1.2.1.1:` יצירת מודל `UserSession` וטבלת `user_sessions` ב-SQLite (`modules/user_accounts/models.py`, `modules/user_accounts/repository.py`).
- `Task 1.2.1.2:` פיתוח `login` ו-`login_with_session` ונתיב `POST /api/auth/login` (`modules/user_accounts/service.py`, `modules/user_accounts/web_server.py`).
- `Task 1.2.1.3:` פיתוח טופס התחברות ב-Frontend ושמירת הטוקן ב-Session (`modules/user_accounts/frontend/index.html`, `modules/user_accounts/frontend/app.js`).

#### User Story 1.2.2: אימות סשן פעיל והתנתקות מהמערכת (Logout)
- **As a** logged-in Event Organizer,
- **I want to** log out of my account when I finish working,
- **So that** no unauthorized person can access my account from my device.

**Acceptance Criteria:**
1. לחיצה על כפתור "התנתק" (`Logout`) מבטלת את תוקף ה-`session_token` בשרת (`is_active = False`).
2. ניסיון לגשת לנתיב מוגן (`GET /api/auth/me`) עם טוקן שהתנתק מחזיר שגיאת הרשאה (`401 Unauthorized`).

**Technical Tasks:**
- `Task 1.2.2.1:` פיתוח `get_authenticated_user` ו-`logout` ב-`UserAccountService` (`modules/user_accounts/service.py`).
- `Task 1.2.2.2:` חשיפת נתיבי `GET /api/auth/me` ו-`POST /api/auth/logout` ובדיקתם ב-`tests/test_user_accounts.py`.

---

### Feature 1.3: Profile Name Update, Forgot Password & Two-Step Verified Credential Changes (עדכון שם, שחזור סיסמה ושינוי אימייל/סיסמה דו-שלבי)

#### User Story 1.3.1: עדכון ישיר של שם פרטי ושם משפחה בפרופיל
- **As a** logged-in Event Organizer,
- **I want to** update my first name and last name directly from my profile page without needing an email verification code,
- **So that** I can quickly fix or update my display name.

**Acceptance Criteria:**
1. במסך הפרופיל ניתן לערוך את השם הפרטי (`first_name`) ושם המשפחה (`last_name`) ולשמור מיד בלחיצה על "שמור שם".
2. השינוי נשמר מיד במסד הנתונים ומתעדכן בכותרת הפרופיל ללא דרישת קוד אימות במייל.

**Technical Tasks:**
- `Task 1.3.1.1:` פיתוח `update_name` ב-`CredentialChangeService` ונתיב `POST /api/auth/profile/update-name` (`modules/user_accounts/credential_change.py`, `modules/user_accounts/web_server.py`).
- `Task 1.3.1.2:` בניית טופס עדכון שם ישיר ב-Frontend וכתיבת בדיקת יחידה (`tests/test_credential_change.py`).

#### User Story 1.3.2: שחזור סיסמה ("שכחתי סיסמה") באמצעות קוד חד-פעמי למייל
- **As an** Event Organizer who forgot their password,
- **I want to** receive a temporary 6-digit verification code to my email address and set a new password,
- **So that** I can recover access to my account securely.

**Acceptance Criteria:**
1. הזנת כתובת אימייל רשומה מייצרת קוד בן 6 ספרות, שומרת אותו מוצפן חד-כיוונית עם תוקף של 15 דקות, ושולחת אותו למייל המשתמש.
2. איפוס הסיסמה מצליח רק בהזנת הקוד הנכון שטרם פג תוקפו וטרם נוצל, ובכפוף לכל חוקי חוזק הסיסמה החדשה (מוזנת פעמיים).

**Technical Tasks:**
- `Task 1.3.2.1:` יצירת מודל `PasswordResetCode` וטבלת `password_reset_codes` (`modules/user_accounts/models.py`, `modules/user_accounts/repository.py`).
- `Task 1.3.2.2:` מימוש `request_password_reset` ו-`reset_password_with_code` (`modules/user_accounts/service.py`).

#### User Story 1.3.3: שינוי אימייל או סיסמה בתהליך דו-שלבי (אימות קוד במייל ומעבר לדף נקי)
- **As a** logged-in Event Organizer,
- **I want to** request an email verification code when choosing to change my email or password, verify the code on a dedicated screen, and then enter my new email or new password on a clean page,
- **So that** sensitive credential changes are both secure and clear to perform.

**Acceptance Criteria:**
1. לחיצה על "שינוי כתובת אימייל" או "שינוי סיסמה" מובילה למסך אימות שבו שולחים בקשה לקוד במייל ומזינים את הקוד בן 6 הספרות.
2. רק לאחר אימות הקוד (`verify_code`) המשתמש מועבר לדף נקי ייעודי להזנת האימייל החדש בלבד (או הסיסמה החדשה פעמיים בלבד).
3. לאחר השמירה הקוד מסומן כנוצל ולא ניתן לשימוש חוזר.

**Technical Tasks:**
- `Task 1.3.3.1:` פיתוח `request_verification_code`, `verify_code`, `change_email`, ו-`change_password` ב-`modules/user_accounts/credential_change.py`.
- `Task 1.3.3.2:` חשיפת נתיבי `/api/auth/credentials/*` ובניית מסך האימות והדפים הנקיים ב-Frontend (`modules/user_accounts/frontend/index.html`, `modules/user_accounts/frontend/app.js`).
- `Task 1.3.3.3:` כתיבת בדיקות יחידה ב-`tests/test_credential_change.py` ו-`tests/test_user_accounts_api.py`.

---

## EPIC 2: Core Event Management (ניהול ליבת האירועים)
**תיאור ה-EPIC:**
יצירה, צפייה, עריכה ומחיקה של ריבוי אירועים פרטיים באופן עצמאי ומבודד לכל מארגן (Objective 1.1 & Scenario 1).

---

### Feature 2.1: Event Creation & Multi-Event Dashboard (יצירת אירועים ולוח אירועים)

#### User Story 2.1.1: יצירת אירוע חדש
- **As an** Event Organizer,
- **I want to** create a new event by entering its name, event type, date, and expected number of attendees,
- **So that** I can start planning my event in an organized structure.

**Acceptance Criteria:**
1. יצירת אירוע דורשת: שם אירוע (`name`), סוג אירוע (`event_type`), תאריך אירוע בפורמט תקין (`event_date`), ומספר משתתפים מתוכנן שלם וחיובי (`expected_attendees >= 1`).
2. האירוע נשמר עם מזהה ייחודי (`event_id`) ומשויך למארגן שיצר אותו (`organizer_id`).

**Technical Tasks:**
- `Task 2.1.1.1:` הגדרת מודל `Event` וטבלת `events` ב-SQLite (`modules/event_management/models.py`, `modules/event_management/repository.py`).
- `Task 2.1.1.2:` פיתוח וולידציית נתוני אירוע `validate_event_data` (`modules/event_management/validators.py`).
- `Task 2.1.1.3:` פיתוח `create_event` ונתיב `POST /api/events/create` (`modules/event_management/service.py`, `modules/event_management/web_server.py`).

#### User Story 2.1.2: צפייה ברשימת האירועים של המארגן ובמסך פרטי אירוע (Dashboard & Overview)
- **As an** Event Organizer,
- **I want to** view a list of all my events sorted by date and open any event's overview screen,
- **So that** I can manage multiple events independently from one account.

**Acceptance Criteria:**
1. המארגן רואה ב-Events Dashboard רק את האירועים המשויכים אליו, ממוינים לפי תאריך האירוע.
2. בחירת אירוע מציגה את כל פרטיו במסך ה-Event Overview.

**Technical Tasks:**
- `Task 2.1.2.1:` פיתוח `list_organizer_events` ו-`get_event` ב-`EventManagementService` (`modules/event_management/service.py`).
- `Task 2.1.2.2:` בניית מסכי `Events Dashboard` ו-`Event Overview` ב-Frontend (`modules/event_management/frontend/index.html`, `modules/event_management/frontend/app.js`).

---

### Feature 2.2: Updating & Deleting Events Independently (עריכה ומחיקה של אירועים בבידוד מלא)

#### User Story 2.2.1: עדכון פרטי אירוע קיים
- **As an** Event Organizer,
- **I want to** edit the name, type, date, or expected number of attendees of an existing event,
- **So that** my event details stay accurate when plans change.

**Acceptance Criteria:**
1. רק המארגן שיצר את האירוע רשאי לעדכן את פרטיו.
2. כל שינוי עובר וולידציה מלאה ונשמר במסד הנתונים מבלי להשפיע על אירועים אחרים של המארגן.

**Technical Tasks:**
- `Task 2.2.1.1:` פיתוח `update_event` ונתיב `POST /api/events/update` (`modules/event_management/service.py`, `modules/event_management/web_server.py`).

#### User Story 2.2.2: מחיקת אירוע מבלי לפגוע באירועים אחרים (Objective 1.1 Success Criteria)
- **As an** Event Organizer,
- **I want to** delete an event that is canceled or no longer needed,
- **So that** it is removed from my dashboard without affecting my other events.

**Acceptance Criteria:**
1. כאשר למארגן יש שני אירועים והוא מוחק אחד מהם, האירוע שנמחק מוסר לחלוטין והאירוע השני נשאר שלם וללא שינוי (Objective 1.1).
2. מארגן אחר אינו יכול למחוק אירוע שאינו בבעלותו.

**Technical Tasks:**
- `Task 2.2.2.1:` פיתוח `delete_event` ונתיב `POST /api/events/delete` (`modules/event_management/service.py`, `modules/event_management/web_server.py`).
- `Task 2.2.2.2:` כתיבת בדיקות יחידה ב-`tests/test_event_management.py` ו-`tests/test_event_management_api.py`.

---

## EPIC 10: Event Collaboration (שיתוף אירוע עם מארגנים נוספים)
**תיאור ה-EPIC:**
מתן אפשרות לבעל אירוע לשתף את האירוע עם מארגנים רשומים נוספים (`co_organizer` / `viewer`), לנהל את רשימת השותפים, ולאפשר לשותפים לצפות באירועים ששותפו איתם.

---

### Feature 10.1: Sharing an Event with Co-Organizers (צירוף מארגנים שותפים לאירוע)

#### User Story 10.1.1: הוספת מארגן שותף לאירוע לפי כתובת אימייל
- **As an** Event Owner,
- **I want to** share my event with another organizer by entering their email address and role,
- **So that** we can collaborate on organizing the event together.

**Acceptance Criteria:**
1. בעל האירוע מזין את כתובת האימייל של השותף (`collaborator_email`) ותפקיד (`co_organizer` או `viewer`).
2. המערכת מוודאת שהאימייל תקין, שבעל האירוע לא מוסיף את עצמו כשותף, ושהשותף טרם נוסף לאותו אירוע.
3. נשלחת הודעת מייל לשותף המעדכנת אותו כי האירוע שותף איתו.

**Technical Tasks:**
- `Task 10.1.1.1:` הגדרת מודל `EventCollaborator` וטבלת `event_collaborators` ב-SQLite (`modules/event_collaboration/models.py`, `modules/event_collaboration/repository.py`).
- `Task 10.1.1.2:` פיתוח וולידציית שיתוף `validate_collaboration_data` (`modules/event_collaboration/validators.py`).
- `Task 10.1.1.3:` פיתוח `add_collaborator` ונתיב `POST /api/collaboration/add` (`modules/event_collaboration/service.py`, `modules/event_collaboration/web_server.py`).

---

### Feature 10.2: Managing Collaborators & Shared Access Verification (ניהול שותפים ובדיקת הרשאות גישה)

#### User Story 10.2.1: צפייה ברשימת השותפים לאירוע ובדיקת הרשאת גישה
- **As an** Event Organizer,
- **I want to** view all collaborators on my event and see events that other organizers have shared with me,
- **So that** I know who has access to each event.

**Acceptance Criteria:**
1. המערכת מחזירה את רשימת כל השותפים המשויכים לאירוע נתון (`list_event_collaborators`).
2. מארגן יכול לשלוף את כל האירועים ששותפו איתו לפי כתובת האימייל שלו (`list_shared_events_for_organizer`).
3. הפונקציה `has_event_access` מאשרת גישה הן לבעל האירוע והן לשותף רשום באירוע, ודוחה משתמשים זרים.

**Technical Tasks:**
- `Task 10.2.1.1:` פיתוח `list_event_collaborators`, `list_shared_events_for_organizer`, ו-`has_event_access` (`modules/event_collaboration/service.py`).
- `Task 10.2.1.2:` בניית ממשק ניהול שותפים ב-Frontend (`modules/event_collaboration/frontend/index.html`, `modules/event_collaboration/frontend/app.js`).

#### User Story 10.2.2: הסרת מארגן שותף מאירוע
- **As an** Event Owner,
- **I want to** remove a collaborator from my event,
- **So that** I can revoke their access when collaboration is no longer needed.

**Acceptance Criteria:**
1. רק בעל האירוע הראשי (`owner_organizer_id`) רשאי להסיר שותף מהאירוע.
2. לאחר ההסרה, ל-`collaborator_email` אין יותר גישה לאירוע (`has_event_access == False`).

**Technical Tasks:**
- `Task 10.2.2.1:` פיתוח `remove_collaborator` ונתיב `POST /api/collaboration/remove` (`modules/event_collaboration/service.py`, `modules/event_collaboration/web_server.py`).
- `Task 10.2.2.2:` כתיבת בדיקות יחידה לשיתוף והסרת שותפים ב-`tests/test_event_collaboration.py` ו-`tests/test_event_collaboration_api.py`.

