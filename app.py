import pickle
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="نظام التنبؤ بمخاطر السكري",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# تنسيق نظيف متوافق مع الوضع الداكن والفاتح + أنيميشن ناعمة للنتيجة فقط
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2.5rem;
    }

    @keyframes fadeSlideUp {
        0% {
            opacity: 0;
            transform: translateY(14px);
        }
        100% {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .hero-box {
        background: linear-gradient(120deg, #0f4c81 0%, #1c7ed6 100%);
        color: #ffffff;
        padding: 22px 26px;
        border-radius: 14px;
        margin-bottom: 20px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
        animation: fadeSlideUp 0.5s ease-out both;
    }
    .hero-box h2 {
        color: #ffffff !important;
        margin: 0 0 6px 0;
        font-size: 1.65rem;
    }
    .hero-box p {
        color: #e7f5ff !important;
        margin: 0;
        font-size: 1rem;
    }

    .result-high {
        background-color: rgba(224, 49, 49, 0.14);
        border: 1px solid rgba(224, 49, 49, 0.45);
        border-right: 6px solid #fa5252;
        border-radius: 12px;
        padding: 20px;
        animation: fadeSlideUp 0.4s ease-out both;
    }
    .result-low {
        background-color: rgba(47, 158, 68, 0.14);
        border: 1px solid rgba(47, 158, 68, 0.45);
        border-right: 6px solid #40c057;
        border-radius: 12px;
        padding: 20px;
        animation: fadeSlideUp 0.4s ease-out both;
    }

    .stButton > button {
        width: 100%;
        background: linear-gradient(90deg, #1971c2 0%, #228be6 100%);
        color: #ffffff !important;
        font-weight: 700;
        font-size: 1.05rem;
        border-radius: 10px;
        padding: 0.7rem 1rem;
        border: none;
        transition: transform 0.15s ease, filter 0.15s ease;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        filter: brightness(1.07);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_artifacts():
    with open("mappings.pkl", "rb") as f:
        mappings = pickle.load(f)
    with open("model.pkl", "rb") as f:
        model = pickle.load(f)
    return mappings, model


try:
    mappings, model = load_artifacts()
except FileNotFoundError as e:
    st.error(
        f"⚠️ خطأ في تحميل الملفات: {e}. تأكد من وجود `mappings.pkl` و `model.pkl` في نفس مسار التطبيق."
    )
    st.stop()

# بانر علوي واضح وغير مقصوص
st.markdown(
    """
    <div class="hero-box">
        <h2>🩺 نظام التقييم الذكي لمخاطر الإصابة بالسكري</h2>
        <p>أدخل المؤشرات الصحية والديموغرافية للحصول على تحليل فوري بنسبة الخطورة مع إمكانية ضبط عتبة القرار.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# القائمة الجانبية
with st.sidebar:
    st.header("⚙️ إعدادات التنبؤ")
    threshold = st.slider(
        "حساسية التشخيص (Decision Threshold)",
        min_value=0.10,
        max_value=0.90,
        value=0.50,
        step=0.05,
        help="خفض القيمة يزيد من حساسية اكتشاف الحالات المعرضة للخطر (Recall).",
    )
    show_balloons = st.toggle("تأثير احتفالي عند انخفاض الخطورة", value=True)
    st.divider()
    st.info(
        "💡 **ملاحظة:** هذا النظام أداة مساعدة لدعم القرار ولا يغني عن الفحص الطبي المخبري."
    )

# الأعمدة الثلاثة باستخدام st.container(border=True) لتجنب مشاكل CSS
col1, col2, col3 = st.columns(3, gap="medium")

with col1:
    with st.container(border=True):
        st.subheader("👤 البيانات الشخصية")
        sex = st.selectbox("النوع (Sex)", options=list(mappings["Sex"].keys()))
        age = st.selectbox(
            "الفئة العمرية (Age)", options=list(mappings["Age"].keys()), index=4
        )
        education = st.selectbox(
            "المستوى التعليمي (Education)",
            options=list(mappings["Education"].keys()),
            index=3,
        )
        income = st.selectbox(
            "مستوى الدخل السنوي (Income)",
            options=list(mappings["Income"].keys()),
            index=4,
        )
        gen_hlth = st.selectbox(
            "التقييم العام للصحة (General Health)",
            options=list(mappings["GenHlth"].keys()),
            index=2,
        )

with col2:
    with st.container(border=True):
        st.subheader("❤️ المؤشرات الحيوية والتاريخ المرضي")
        bmi = st.number_input(
            "مؤشر كتلة الجسم (BMI)",
            min_value=10.0,
            max_value=70.0,
            value=26.5,
            step=0.1,
        )
        high_bp = st.radio(
            "هل تعاني من ارتفاع ضغط الدم؟ (HighBP)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )
        high_chol = st.radio(
            "هل تعاني من ارتفاع الكوليسترول؟ (HighChol)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )
        chol_check = st.radio(
            "هل فحصت الكوليسترول خلال آخر 5 سنوات؟ (CholCheck)",
            options=list(mappings["binary_cols"].keys()),
            index=1,
            horizontal=True,
        )
        stroke = st.radio(
            "هل سبق الإصابة بسكتة دماغية؟ (Stroke)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )
        heart_disease = st.radio(
            "أمراض القلب التاجية أو نوبة قلبية؟ (HeartDiseaseorAttack)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )

with col3:
    with st.container(border=True):
        st.subheader("🏃 نمط الحياة والصحة العامة")
        smoker = st.radio(
            "هل دخنت 100 سيجارة على الأقل في حياتك؟ (Smoker)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )
        phys_activity = st.radio(
            "هل مارست نشاطاً بدنياً خلال آخر 30 يوماً؟ (PhysActivity)",
            options=list(mappings["binary_cols"].keys()),
            index=1,
            horizontal=True,
        )
        fruits = st.radio(
            "هل تتناول الفاكهة يومياً؟ (Fruits)",
            options=list(mappings["binary_cols"].keys()),
            index=1,
            horizontal=True,
        )
        veggies = st.radio(
            "هل تتناول الخضروات يومياً؟ (Veggies)",
            options=list(mappings["binary_cols"].keys()),
            index=1,
            horizontal=True,
        )
        hvy_alcohol = st.radio(
            "هل يوجد استهلاك مفرط للكحول؟ (HvyAlcoholConsump)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )
        diff_walk = st.radio(
            "هل تواجه صعوبة في المشي أو صعود الدرج؟ (DiffWalk)",
            options=list(mappings["binary_cols"].keys()),
            horizontal=True,
        )

with st.expander("🏥 بيانات الرعاية الصحية والأيام المرضية (إضافي)"):
    sub_c1, sub_c2, sub_c3, sub_c4 = st.columns(4)
    with sub_c1:
        any_healthcare = st.selectbox(
            "تغطية تأمين صحي (AnyHealthcare)",
            options=list(mappings["binary_cols"].keys()),
            index=1,
        )
    with sub_c2:
        no_doc_cost = st.selectbox(
            "تعذر زيارة الطبيب بسبب التكلفة (NoDocbcCost)",
            options=list(mappings["binary_cols"].keys()),
        )
    with sub_c3:
        ment_hlth = st.slider(
            "أيام سوء الصحة النفسية (آخر 30 يوم)", 0, 30, 0
        )
    with sub_c4:
        phys_hlth = st.slider(
            "أيام سوء الصحة الجسدية (آخر 30 يوم)", 0, 30, 0
        )

st.write("")

if st.button("🔍 تحليل البيانات وعرض النتيجة"):
    with st.spinner("جاري تحليل المؤشرات الصحية وحساب نسبة الخطورة..."):
        b_map = mappings["binary_cols"]

        input_data = {
            "HighBP": b_map[high_bp],
            "HighChol": b_map[high_chol],
            "CholCheck": b_map[chol_check],
            "BMI": float(bmi),
            "Smoker": b_map[smoker],
            "Stroke": b_map[stroke],
            "HeartDiseaseorAttack": b_map[heart_disease],
            "PhysActivity": b_map[phys_activity],
            "Fruits": b_map[fruits],
            "Veggies": b_map[veggies],
            "HvyAlcoholConsump": b_map[hvy_alcohol],
            "AnyHealthcare": b_map[any_healthcare],
            "NoDocbcCost": b_map[no_doc_cost],
            "GenHlth": mappings["GenHlth"][gen_hlth],
            "MentHlth": int(ment_hlth),
            "PhysHlth": int(phys_hlth),
            "DiffWalk": b_map[diff_walk],
            "Sex": mappings["Sex"][sex],
            "Age": mappings["Age"][age],
            "Education": mappings["Education"][education],
            "Income": mappings["Income"][income],
        }

        features_df = pd.DataFrame([input_data])

        if hasattr(model, "feature_names_in_"):
            features_df = features_df[model.feature_names_in_]

        if hasattr(model, "predict_proba"):
            proba = model.predict_proba(features_df)[0]
            risk_prob = proba[1] if len(proba) == 2 else max(proba[1:])
            prediction = 1 if risk_prob >= threshold else 0
        else:
            prediction = int(model.predict(features_df)[0])
            risk_prob = 1.0 if prediction == 1 else 0.0

    st.divider()
    res_col1, res_col2 = st.columns([2.2, 1], vertical_alignment="center")

    with res_col1:
        if prediction == 1:
            st.markdown(
                f"""
                <div class="result-high">
                    <h3>⚠️ مؤشر خطورة مرتفع — {risk_prob:.1%}</h3>
                    <p>تشير المدخلات الحالية إلى وجود عوامل خطورة تستدعي المتابعة الطبية وإجراء فحوصات سكر الدم التراكمي (HbA1c) وسكر الصائم.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="result-low">
                    <h3>✅ مؤشر خطورة منخفض — {risk_prob:.1%}</h3>
                    <p>المؤشرات الحالية تقع ضمن النطاق الآمن نسبياً. يُنصح بالاستمرار على نمط الحياة الصحي والفحص الدوري.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if show_balloons:
                st.balloons()

        st.write("")
        st.progress(float(min(max(risk_prob, 0.0), 1.0)))

    with res_col2:
        st.metric(
            label="نسبة الخطورة المحسوبة",
            value=f"{risk_prob:.1%}",
            delta=f"العتبة: {threshold:.0%}",
            delta_color="inverse",
        )

    with st.expander("📋 عرض جدول البيانات الرقمية المُرسلة للموديل"):
        st.dataframe(features_df, width="stretch")