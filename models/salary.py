from database.connection import execute_query


class SalaryModel:

    @staticmethod
    def get_by_employee(employee_id):
        return execute_query(
            "SELECT * FROM salary_structures WHERE employee_id = %s",
            (employee_id,), fetch_one=True
        )

    @staticmethod
    def upsert(employee_id, data):
        existing = SalaryModel.get_by_employee(employee_id)

        allowed = [
            'monthly_wage', 'working_days_per_week', 'break_time_hours',
            'basic_percentage', 'hra_percentage', 'standard_allowance',
            'perf_bonus_percentage', 'lta_percentage',
            'pf_employee_pct', 'pf_employer_pct', 'professional_tax'
        ]

        clean = {}
        for k in allowed:
            if k in data and data[k] is not None:
                clean[k] = data[k]

        if existing:
            if not clean:
                return existing['id']
            updates = ', '.join(f"{k} = %s" for k in clean)
            values = list(clean.values()) + [existing['id']]
            execute_query(
                f"UPDATE salary_structures SET {updates} WHERE id = %s",
                tuple(values), commit=True
            )
            return existing['id']
        else:
            clean['employee_id'] = employee_id
            columns = ', '.join(clean.keys())
            placeholders = ', '.join(['%s'] * len(clean))
            return execute_query(
                f"INSERT INTO salary_structures ({columns}) VALUES ({placeholders})",
                tuple(clean.values()), commit=True
            )

    @staticmethod
    def compute_breakdown(salary):
        if not salary:
            return None

        wage = float(salary['monthly_wage'])
        basic = wage * float(salary['basic_percentage']) / 100
        hra = basic * float(salary['hra_percentage']) / 100
        std_allowance = float(salary['standard_allowance'])
        perf_bonus = basic * float(salary['perf_bonus_percentage']) / 100
        lta = basic * float(salary['lta_percentage']) / 100
        fixed = max(0, wage - (basic + hra + std_allowance + perf_bonus + lta))

        pf_employee = basic * float(salary['pf_employee_pct']) / 100
        pf_employer = basic * float(salary['pf_employer_pct']) / 100
        prof_tax = float(salary['professional_tax'])

        gross = wage
        total_deductions = pf_employee + prof_tax
        net = gross - total_deductions

        return {
            'gross': round(gross, 2),
            'basic': round(basic, 2),
            'hra': round(hra, 2),
            'standard_allowance': round(std_allowance, 2),
            'performance_bonus': round(perf_bonus, 2),
            'lta': round(lta, 2),
            'fixed_allowance': round(fixed, 2),
            'pf_employee': round(pf_employee, 2),
            'pf_employer': round(pf_employer, 2),
            'professional_tax': round(prof_tax, 2),
            'total_deductions': round(total_deductions, 2),
            'net_salary': round(net, 2),
            'annual_ctc': round((gross + pf_employer) * 12, 2)
        }
