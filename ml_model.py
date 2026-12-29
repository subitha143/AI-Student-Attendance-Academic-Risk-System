
import numpy as np
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# Generate sample training data for project prototype
np.random.seed(42)

number_of_students = 1000

attendance = np.random.uniform(30, 100, number_of_students)
internal_marks = np.random.uniform(20, 100, number_of_students)
quiz_marks = np.random.uniform(20, 100, number_of_students)
assignment_marks = np.random.uniform(20, 100, number_of_students)

# Sample risk labels based on academic indicators
risk_score = (
    0.35 * (100 - attendance)
    + 0.40 * (100 - internal_marks)
    + 0.15 * (100 - quiz_marks)
    + 0.10 * (100 - assignment_marks)
)

risk_level = np.where(
    risk_score < 30, "Low",
    np.where(risk_score < 60, "Medium", "High")
)

# Prepare features and labels
X = np.column_stack((
    attendance,
    internal_marks,
    quiz_marks,
    assignment_marks
))

y = risk_level

# Split training and testing data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Create and train ML model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)

model.fit(X_train, y_train)

# Test model accuracy
predictions = model.predict(X_test)
accuracy = accuracy_score(y_test, predictions)

print("ML Model Training Completed!")
print("Model Accuracy:", round(accuracy * 100, 2), "%")

# Save trained model
joblib.dump(model, "risk_model.pkl")

print("Model saved successfully as risk_model.pkl")


# Test with one sample student
sample_student = [[75, 65, 70, 80]]

result = model.predict(sample_student)

print("Sample Student Risk Level:", result[0])
