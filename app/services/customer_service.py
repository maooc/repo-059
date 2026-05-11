from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException
from app.models.models import Customer, CustomerStatus, Tag
from app.schemas.schemas import (
    CustomerCreate, CustomerUpdate, CustomerResponse,
    CustomerDetailResponse, PaginatedResponse, ActivityResponse
)
from app.repositories.customer_repository import CustomerRepository


def _get_tag_names(customer: Customer) -> Optional[List[str]]:
    if customer.tags:
        return [tag.name for tag in customer.tags]
    return None


def _build_customer_response(customer: Customer) -> CustomerResponse:
    return CustomerResponse(
        id=customer.id,
        name=customer.name,
        phone=customer.phone,
        email=customer.email,
        address=customer.address,
        industry=customer.industry,
        website=customer.website,
        description=customer.description,
        responsible_id=customer.responsible_id,
        creator_id=customer.creator_id,
        status=customer.status,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
        tags=_get_tag_names(customer)
    )


class CustomerService:
    def __init__(self):
        self.repository = CustomerRepository()

    def create_customer(
        self, db: Session, customer_in: CustomerCreate, tenant_id: int, user_id: int
    ) -> CustomerResponse:
        customer_data = customer_in.model_dump()
        customer_data["creator_id"] = user_id
        
        db_customer = Customer(
            name=customer_data["name"],
            phone=customer_data.get("phone"),
            email=customer_data.get("email"),
            address=customer_data.get("address"),
            industry=customer_data.get("industry"),
            website=customer_data.get("website"),
            description=customer_data.get("description"),
            responsible_id=customer_data.get("responsible_id"),
            creator_id=user_id,
            tenant_id=tenant_id,
            status=CustomerStatus.ACTIVE
        )
        
        db.add(db_customer)
        db.flush()
        
        tag_names = customer_data.get("tags")
        if tag_names is not None:
            tags = self.repository.get_or_create_tags(db, tenant_id, tag_names)
            self.repository.update_customer_tags(db, db_customer, tags)
        
        db.commit()
        db.refresh(db_customer)
        
        return _build_customer_response(db_customer)

    def get_customer_by_id(
        self, db: Session, customer_id: int, tenant_id: int
    ) -> CustomerResponse:
        customer = db.query(Customer).options(joinedload(Customer.tags)).filter(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id
        ).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        return _build_customer_response(customer)

    def get_customer_detail(
        self, db: Session, customer_id: int, tenant_id: int
    ) -> CustomerDetailResponse:
        customer = db.query(Customer).options(joinedload(Customer.tags)).filter(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id
        ).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        contact_count = self.repository.get_contact_count(db, customer_id, tenant_id)
        last_activity_at = self.repository.get_last_activity_time(db, customer_id, tenant_id)
        recent_activities = self.repository.get_recent_activities(db, customer_id, tenant_id, limit=5)
        
        activity_responses = [
            ActivityResponse.model_validate(activity) for activity in recent_activities
        ]
        
        return CustomerDetailResponse(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            email=customer.email,
            address=customer.address,
            industry=customer.industry,
            website=customer.website,
            description=customer.description,
            responsible_id=customer.responsible_id,
            creator_id=customer.creator_id,
            status=customer.status,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
            contact_count=contact_count,
            last_activity_at=last_activity_at,
            recent_activities=activity_responses,
            tags=_get_tag_names(customer)
        )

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
    ) -> PaginatedResponse:
        customers, total = self.repository.search_customers(
            db=db,
            tenant_id=tenant_id,
            keyword=keyword,
            status=status,
            responsible_id=responsible_id,
            tags=tags,
            exclude_tags=exclude_tags,
            has_tags=has_tags,
            page=page,
            page_size=page_size
        )
        
        total_pages = (total + page_size - 1) // page_size
        
        customer_responses = [
            _build_customer_response(customer) for customer in customers
        ]
        
        return PaginatedResponse(
            items=customer_responses,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

    def update_customer(
        self, db: Session, customer_id: int, customer_in: CustomerUpdate, tenant_id: int
    ) -> CustomerResponse:
        customer = db.query(Customer).options(joinedload(Customer.tags)).filter(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id
        ).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        update_data = customer_in.model_dump(exclude_unset=True)
        
        tags_to_update = update_data.pop("tags", None)
        
        for field, value in update_data.items():
            if value is not None:
                setattr(customer, field, value)
        
        if tags_to_update is not None:
            tags = self.repository.get_or_create_tags(db, tenant_id, tags_to_update)
            self.repository.update_customer_tags(db, customer, tags)
        
        db.commit()
        db.refresh(customer)
        
        return _build_customer_response(customer)

    def archive_customer(
        self, db: Session, customer_id: int, tenant_id: int
    ) -> CustomerResponse:
        customer = db.query(Customer).options(joinedload(Customer.tags)).filter(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id
        ).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        customer.status = CustomerStatus.ARCHIVED
        db.commit()
        db.refresh(customer)
        
        return _build_customer_response(customer)
