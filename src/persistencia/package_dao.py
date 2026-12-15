from dominio import Package
from persistencia.base_dao import BaseDAO


class PackageDAO(BaseDAO):
    model_class = Package
    table = 'packages'
    primary_key = 'package_id'
    columns = ('name', 'base_price', 'is_active')

    @classmethod
    def list_summary(cls, db, active_only=False):
        condition = 'WHERE p.is_active=1' if active_only else ''
        return db.all(f'''SELECT p.package_id,p.name,p.base_price,p.is_active,
            (SELECT COUNT(*) FROM package_destinations pd WHERE pd.package_id=p.package_id)
            AS destinations_count FROM packages p {condition} ORDER BY p.package_id''')
