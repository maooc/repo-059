from datetime import datetime, timedelta
from typing import List, Optional, Set
from sqlalchemy import or_, func, and_
from sqlalchemy.orm import Session, joinedload
from app.models.models import Customer, CustomerStatus, Activity, Tag, customer_tags
from app.schemas.schemas import CustomerCreate, CustomerUpdate
from app.repositories.base_repository import BaseRepository


class CustomerRepository(BaseRepository[Customer, CustomerCreate, CustomerUpdate]):
    def __init__(self):
        super().__init__(Customer)

    def search_customers(
        self,
        db: Session,
        tenant_id: int,
        keyword: Optional[str] = None,
        status: Optional[CustomerStatus] = None,
        responsible_id: Optional[int] = None,
        tags: Optional[List[str]] = None,
        exclude_tags: Optional[List[str]] = None,
        has_tags: Optional[bool] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[List[Customer], int]:
        base_query = db.query(Customer).filter(Customer.tenant_id == tenant_id)

        if keyword:
            keyword = f"%{keyword}%"
            base_query = base_query.filter(
                or_(
                    Customer.name.ilike(keyword),
                    Customer.email.ilike(keyword),
                    Customer.phone.ilike(keyword),
                    Customer.industry.ilike(keyword),
                )
            )

        if status:
            base_query = base_query.filter(Customer.status == status)

        if responsible_id:
            base_query = base_query.filter(Customer.responsible_id == responsible_id)

        if tags and len(tags) > 0:
            for tag_name in tags:
                tag = db.query(Tag).filter(
                    Tag.tenant_id == tenant_id,
                    Tag.name == tag_name.strip()
                ).first()
                if tag:
                    base_query = base_query.filter(Customer.tags.any(Tag.id == tag.id))
                else:
                    base_query = base_query.filter(False)

        if exclude_tags and len(exclude_tags) > 0:
            exclude_tag_ids = []
            for tag_name in exclude_tags:
                tag = db.query(Tag).filter(
                    Tag.tenant_id == tenant_id,
                    Tag.name == tag_name.strip()
                ).first()
                if tag:
                    exclude_tag_ids.append(tag.id)
            if exclude_tag_ids:
                exclude_subquery = db.query(customer_tags.c.customer_id).filter(
                    customer_tags.c.tag_id.in_(exclude_tag_ids)
                ).distinct()
                base_query = base_query.filter(~Customer.id.in_(exclude_subquery))

        if has_tags is not None:
            if has_tags:
                has_tags_subquery = db.query(customer_tags.c.customer_id).distinct()
                base_query = base_query.filter(Customer.id.in_(has_tags_subquery))
            else:
                has_tags_subquery = db.query(customer_tags.c.customer_id).distinct()
                base_query = base_query.filter(~Customer.id.in_(has_tags_subquery))

        total = base_query.count()

        offset = (page - 1) * page_size
        customer_ids = [
            row.id for row in base_query.order_by(Customer.created_at.desc())
            .offset(offset).limit(page_size).all()
        ]

        customers = []
        if customer_ids:
            customers = db.query(Customer).options(joinedload(Customer.tags)).filter(
                Customer.id.in_(customer_ids)
            ).all()
            
            id_to_customer = {c.id: c for c in customers}
            customers = [id_to_customer[cid] for cid in customer_ids if cid in id_to_customer]

        return customers, total

    def get_with_details(self, db: Session, id: int, tenant_id: int) -> Optional[Customer]:
        from app.models.models import Contact, Activity

        customer = db.query(Customer).filter(
            Customer.id == id,
            Customer.tenant_id == tenant_id
        ).first()

        if not customer:
            return None

        return customer

    def get_contact_count(self, db: Session, customer_id: int, tenant_id: int) -> int:
        from app.models.models import Contact
        return db.query(Contact).filter(
            Contact.customer_id == customer_id,
            Contact.tenant_id == tenant_id
        ).count()

    def get_last_activity_time(self, db: Session, customer_id: int, tenant_id: int) -> Optional:
        from app.models.models import Activity
        from sqlalchemy import desc

        activity = db.query(Activity).filter(
            Activity.customer_id == customer_id,
            Activity.tenant_id == tenant_id
        ).order_by(desc(Activity.created_at)).first()

        if activity:
            return activity.created_at
        return None

    def get_recent_activities(self, db: Session, customer_id: int, tenant_id: int, limit: int = 5) -> List:
        from app.models.models import Activity
        from sqlalchemy import desc

        return db.query(Activity).filter(
            Activity.customer_id == customer_id,
            Activity.tenant_id == tenant_id
        ).order_by(desc(Activity.created_at)).limit(limit).all()

    def archive(self, db: Session, id: int, tenant_id: int) -> Optional[Customer]:
        customer = self.get_by_id(db, id, tenant_id)
        if customer:
            customer.status = CustomerStatus.ARCHIVED
            db.add(customer)
            db.commit()
            db.refresh(customer)
        return customer

    def count_by_status(self, db: Session, tenant_id: int) -> dict:
        from sqlalchemy import case

        total = db.query(func.count(Customer.id)).filter(
            Customer.tenant_id == tenant_id
        ).scalar() or 0

        active_count = db.query(func.count(Customer.id)).filter(
            Customer.tenant_id == tenant_id,
            Customer.status == CustomerStatus.ACTIVE
        ).scalar() or 0

        archived_count = db.query(func.count(Customer.id)).filter(
            Customer.tenant_id == tenant_id,
            Customer.status == CustomerStatus.ARCHIVED
        ).scalar() or 0

        return {
            "total": total,
            "active": active_count,
            "archived": archived_count
        }

    def count_new_last_7_days(self, db: Session, tenant_id: int) -> int:
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        count = db.query(func.count(Customer.id)).filter(
            Customer.tenant_id == tenant_id,
            Customer.created_at >= seven_days_ago
        ).scalar() or 0
        return count

    def count_silent_customers(self, db: Session, tenant_id: int, days_threshold: int) -> int:
        threshold_date = datetime.utcnow() - timedelta(days=days_threshold)

        active_customers = db.query(Customer.id).filter(
            Customer.tenant_id == tenant_id,
            Customer.status == CustomerStatus.ACTIVE
        )

        recent_activity_customer_ids = db.query(Activity.customer_id).filter(
            Activity.tenant_id == tenant_id,
            Activity.created_at >= threshold_date
        ).distinct().all()

        recent_ids = {row[0] for row in recent_activity_customer_ids}

        silent_count = 0
        for customer_row in active_customers.all():
            if customer_row[0] not in recent_ids:
                silent_count += 1

        return silent_count

    def get_or_create_tags(self, db: Session, tenant_id: int, tag_names: List[str]) -> List[Tag]:
        tags = []
        seen_names = set()
        for name in tag_names:
            stripped_name = name.strip()
            if not stripped_name:
                continue
            if stripped_name in seen_names:
                continue
            seen_names.add(stripped_name)
            tag = db.query(Tag).filter(
                Tag.tenant_id == tenant_id,
                Tag.name == stripped_name
            ).first()
            if not tag:
                tag = Tag(tenant_id=tenant_id, name=stripped_name)
                db.add(tag)
                db.flush()
            tags.append(tag)
        return tags

    def update_customer_tags(self, db: Session, customer: Customer, tags: List[Tag]) -> None:
        existing_tag_ids = {tag.id for tag in customer.tags}
        new_tag_ids = {tag.id for tag in tags}

        tags_to_remove = [tag for tag in customer.tags if tag.id not in new_tag_ids]
        for tag in tags_to_remove:
            customer.tags.remove(tag)

        tags_to_add = [tag for tag in tags if tag.id not in existing_tag_ids]
        for tag in tags_to_add:
            customer.tags.append(tag)

    def count_untagged_customers(self, db: Session, tenant_id: int) -> int:
        tagged_customer_ids = db.query(customer_tags.c.customer_id).distinct()
        untagged_count = db.query(func.count(Customer.id)).filter(
            Customer.tenant_id == tenant_id,
            ~Customer.id.in_(tagged_customer_ids)
        ).scalar() or 0
        return untagged_count

    def count_by_tags(self, db: Session, tenant_id: int) -> List[dict]:
        results = db.query(
            Tag.name,
            func.count(customer_tags.c.customer_id).label('count')
        ).join(
            customer_tags, Tag.id == customer_tags.c.tag_id
        ).filter(
            Tag.tenant_id == tenant_id
        ).group_by(
            Tag.id, Tag.name
        ).order_by(
            func.count(customer_tags.c.customer_id).desc()
        ).all()

        return [{"tag": row.name, "count": row.count} for row in results]
