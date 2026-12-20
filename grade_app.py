
import streamlit as st

# --------------------------------
# 1. Page Configuration
# --------------------------------

st.set_page_config(
    page_title="Student Grade Manager",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Student Grade Manager")
st.write("Add students, calculate grades and view class performance.")

# --------------------------------
# 2. Grade Calculation Function
# --------------------------------

def get_grade(mark):

    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"


# --------------------------------
# 3. Initialize Session State
# --------------------------------

if "students" not in st.session_state:
    st.session_state.students = []


# --------------------------------
# 4. Student Input Form
# --------------------------------

st.subheader("Add a New Student")

with st.form("add_student_form"):

    name = st.text_input("Student Name")

    mark = st.number_input(
        "Student Mark",
        min_value=0,
        max_value=100,
        value=0,
        step=1
    )

    submit = st.form_submit_button("Add Student")

    if submit:

        if not name.strip():
            st.error("Please enter the student's name.")

        else:

            grade = get_grade(mark)

            student = {
                "Name": name.strip(),
                "Mark": mark,
                "Grade": grade
            }

            st.session_state.students.append(student)

            st.success(f"{name} added successfully!")


# --------------------------------
# 5. Display Student Records
# --------------------------------

st.divider()

st.subheader("Student Performance")

if st.session_state.students:

    st.dataframe(
        st.session_state.students,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------
    # 6. Calculate Class Statistics
    # --------------------------------

    marks = [
        student["Mark"]
        for student in st.session_state.students
    ]

    average = sum(marks) / len(marks)
    highest = max(marks)
    lowest = min(marks)

    # --------------------------------
    # 7. Display Metrics
    # --------------------------------

    st.subheader("Class Statistics")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Class Average",
        f"{average:.2f}"
    )

    col2.metric(
        "Highest Mark",
        highest
    )

    col3.metric(
        "Lowest Mark",
        lowest
    )

else:

    st.info("No students added yet. Please add your first student.")

# --------------------------------
# 8. Footer
# --------------------------------

st.divider()

st.caption("Student Grade Manager | Built using Python and Streamlit")
