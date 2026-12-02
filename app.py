
import streamlit as st
import pandas as pd
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from datetime import date

st.set_page_config(
    page_title="Student Management System",
    page_icon="🎓",
    layout="wide"
)


# MongoDB Connection
@st.cache_resource
def connect_db():

    client = MongoClient(
        st.secrets["MONGODB_URI"],
        serverSelectionTimeoutMS=10000
    )

    client.admin.command("ping")

    db = client["student_db"]

    students = db["students"]
    attendance_collection = db["attendance"]
    marks_collection = db["marks"]

    students.create_index(
        "Roll Number",
        unique=True
    )

    attendance_collection.create_index(
        [("Roll Number", 1), ("Date", 1)],
        unique=True
    )

    marks_collection.create_index(
        [("Roll Number", 1), ("Subject", 1)],
        unique=True
    )

    return students, attendance_collection, marks_collection


try:
    students, attendance_collection, marks_collection = connect_db()

except Exception as e:
    st.error("MongoDB Connection Failed!")
    st.error(str(e))
    st.stop()


# Grade Calculation
def calculate_grade(percentage):

    if percentage >= 90:
        return "A+"
    elif percentage >= 80:
        return "A"
    elif percentage >= 70:
        return "B"
    elif percentage >= 60:
        return "C"
    elif percentage >= 50:
        return "D"
    else:
        return "F"


# Sidebar Navigation
st.sidebar.title("🎓 Student Management")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Student",
        "View Students",
        "Attendance",
        "Marks"
    ]
)


# Dashboard
if menu == "Dashboard":

    st.title("📊 Student Management Dashboard")

    total = students.count_documents({})

    present = attendance_collection.count_documents({
        "Date": str(date.today()),
        "Status": "Present"
    })

    absent = attendance_collection.count_documents({
        "Date": str(date.today()),
        "Status": "Absent"
    })

    total_marks = marks_collection.count_documents({})

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Students", total)
    col2.metric("Present Today", present)
    col3.metric("Absent Today", absent)
    col4.metric("Marks Records", total_marks)

    st.success("MongoDB Database Connected!")

    st.info("Welcome to Student Management System!")


# Add Student
elif menu == "Add Student":

    st.title("➕ Add New Student")

    with st.form("student_form"):

        name = st.text_input("Student Name")
        roll = st.text_input("Roll Number")
        email = st.text_input("Email")
        course = st.text_input("Course")

        submit = st.form_submit_button("Add Student")

        if submit:

            if not all([
                name.strip(),
                roll.strip(),
                email.strip(),
                course.strip()
            ]):

                st.error("Please fill all fields!")

            else:

                try:

                    students.insert_one({
                        "Name": name.strip(),
                        "Roll Number": roll.strip(),
                        "Email": email.strip(),
                        "Course": course.strip()
                    })

                    st.success("Student Added Successfully!")

                except DuplicateKeyError:
                    st.error("Roll Number Already Exists!")

                except Exception as e:
                    st.error(str(e))


# View Students
elif menu == "View Students":

    st.title("👨‍🎓 View All Students")

    records = list(
        students.find({}, {"_id": 0})
    )

    if records:

        df = pd.DataFrame(records)

        st.dataframe(
            df,
            use_container_width=True
        )

    else:

        st.info("No Students Found!")


# Attendance Management
elif menu == "Attendance":

    st.title("📅 Attendance Management")

    student_list = list(
        students.find({}, {"_id": 0})
    )

    if not student_list:

        st.warning("Please add students first!")

    else:

        st.subheader("Mark Student Attendance")

        student_options = {
            f'{s["Name"]} ({s["Roll Number"]})': s
            for s in student_list
        }

        selected = st.selectbox(
            "Select Student",
            list(student_options.keys())
        )

        student = student_options[selected]

        attendance_date = st.date_input(
            "Select Date",
            value=date.today(),
            max_value=date.today()
        )

        status = st.radio(
            "Attendance Status",
            ["Present", "Absent"],
            horizontal=True
        )

        if st.button("Save Attendance"):

            try:

                attendance_collection.update_one(
                    {
                        "Roll Number": student["Roll Number"],
                        "Date": str(attendance_date)
                    },
                    {
                        "$set": {
                            "Name": student["Name"],
                            "Course": student["Course"],
                            "Status": status
                        }
                    },
                    upsert=True
                )

                st.success("Attendance Saved Successfully!")

            except Exception as e:

                st.error(f"Error: {e}")

        st.divider()

        st.subheader("📋 Attendance History")

        records = list(
            attendance_collection.find(
                {},
                {"_id": 0}
            ).sort("Date", -1)
        )

        if records:

            df = pd.DataFrame(records)

            st.dataframe(
                df,
                use_container_width=True
            )

            present_count = sum(
                1 for r in records
                if r["Status"] == "Present"
            )

            absent_count = sum(
                1 for r in records
                if r["Status"] == "Absent"
            )

            col1, col2 = st.columns(2)

            col1.metric("Present Records", present_count)
            col2.metric("Absent Records", absent_count)

        else:

            st.info("No Attendance Records Found!")


# Marks Management
elif menu == "Marks":

    st.title("📝 Student Marks Management")

    student_list = list(
        students.find({}, {"_id": 0})
    )

    if not student_list:

        st.warning("Please add students first!")

    else:

        st.subheader("➕ Add / Update Student Marks")

        student_options = {
            f'{s["Name"]} ({s["Roll Number"]})': s
            for s in student_list
        }

        selected = st.selectbox(
            "Select Student",
            list(student_options.keys()),
            key="marks_student"
        )

        student = student_options[selected]

        with st.form("marks_form"):

            subject = st.text_input("Subject Name")

            col1, col2 = st.columns(2)

            with col1:
                maximum = st.number_input(
                    "Maximum Marks",
                    min_value=1,
                    max_value=1000,
                    value=100
                )

            with col2:
                obtained = st.number_input(
                    "Obtained Marks",
                    min_value=0,
                    max_value=1000,
                    value=0
                )

            save_marks = st.form_submit_button(
                "Save Marks"
            )

            if save_marks:

                if not subject.strip():

                    st.error("Please enter subject name!")

                elif obtained > maximum:

                    st.error(
                        "Obtained marks cannot exceed maximum marks!"
                    )

                else:

                    percentage = (
                        obtained / maximum
                    ) * 100

                    grade = calculate_grade(percentage)

                    try:

                        marks_collection.update_one(

                            {
                                "Roll Number": student["Roll Number"],
                                "Subject": subject.strip().lower()
                            },

                            {
                                "$set": {
                                    "Name": student["Name"],
                                    "Roll Number": student["Roll Number"],
                                    "Course": student["Course"],
                                    "Subject": subject.strip(),
                                    "Obtained Marks": obtained,
                                    "Maximum Marks": maximum,
                                    "Percentage": round(percentage, 2),
                                    "Grade": grade,
                                    "Date": str(date.today())
                                }
                            },

                            upsert=True
                        )

                        st.success(
                            f"Marks Saved Successfully! Grade: {grade}"
                        )

                    except Exception as e:

                        st.error(str(e))

        st.divider()

        # Student-wise Marks Summary
        st.subheader("📊 Student Marks Summary")

        all_marks = list(
            marks_collection.find(
                {"Roll Number": student["Roll Number"]},
                {"_id": 0}
            )
        )

        if all_marks:

            total_obtained = sum(
                m["Obtained Marks"] for m in all_marks
            )

            total_maximum = sum(
                m["Maximum Marks"] for m in all_marks
            )

            overall_percentage = (
                total_obtained / total_maximum
            ) * 100 if total_maximum > 0 else 0

            overall_grade = calculate_grade(
                overall_percentage
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Obtained",
                total_obtained
            )

            col2.metric(
                "Total Maximum",
                total_maximum
            )

            col3.metric(
                "Percentage",
                f"{overall_percentage:.2f}%"
            )

            col4.metric(
                "Overall Grade",
                overall_grade
            )

            st.subheader("📚 Subject-wise Marks")

            df = pd.DataFrame(all_marks)

            st.dataframe(
                df,
                use_container_width=True
            )

        else:

            st.info("No Marks Records Found For This Student!")

        st.divider()

        # All Students Marks
        st.subheader("👨‍🎓 All Students Marks Records")

        all_records = list(
            marks_collection.find(
                {},
                {"_id": 0}
            )
        )

        if all_records:

            st.dataframe(
                pd.DataFrame(all_records),
                use_container_width=True
            )

        else:

            st.info("No Marks Records Available!")

        st.divider()

        # Delete Marks
        st.subheader("🗑️ Delete Marks Record")

        if all_marks:

            delete_options = {
                f'{m["Subject"]} - {m["Obtained Marks"]}/{m["Maximum Marks"]}': m
                for m in marks_collection.find({
                    "Roll Number": student["Roll Number"]
                })
            }

            selected_record = st.selectbox(
                "Select Record to Delete",
                list(delete_options.keys())
            )

            if st.button("Delete Marks Record"):

                record = delete_options[selected_record]

                marks_collection.delete_one({
                    "_id": record["_id"]
                })

                st.success("Marks Record Deleted!")

                st.rerun()

        else:

            st.info("No record available to delete.")
