
    all_grades = list(grades_collection.find({'graded_by': teacher}))
    if all_grades:
        grade_values = [grade['grade'] for grade in all_grades]
        avg_grade = round(sum(grade_values) / len(grade_values), 2)
        grade_distribution = {
            'A': len([g for g in grade_values if g >= 90]),
            'B': len([g for g in grade_values if 80 <= g < 90]),
            'C': len([g for g in grade_values if 70 <= g < 80]),