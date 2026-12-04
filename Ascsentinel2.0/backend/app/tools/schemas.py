
from typing import Annotated, Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator
)


class GetCustomerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]


class SendEmailInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipient: Annotated[
        str,
        StringConstraints(min_length=5, max_length=254, strip_whitespace=True)
    ]

    body: Annotated[
        str,
        StringConstraints(min_length=1, max_length=5000, strip_whitespace=True)
    ]


class UpdateCustomerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]

    name: Annotated[
        str,
        StringConstraints(min_length=2, max_length=100, strip_whitespace=True)
    ] | None = None

    email: Annotated[
        str,
        StringConstraints(min_length=5, max_length=254, strip_whitespace=True)
    ] | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if self.name is None and self.email is None:
            raise ValueError("At least one field must be updated")
        return self



class IssueRefundInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]

    amount: float = Field(gt=0, le=100000)


class GetTransactionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_id: Annotated[
        str | None,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ] = None

    customer_id: Annotated[
        str | None,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ] = None



class ExportCustomerDataInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]


class DeleteCustomerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]

    reason: Annotated[
        str,
        StringConstraints(min_length=5, max_length=500, strip_whitespace=True)
    ]


class ChangeUserRoleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: Annotated[
        str,
        StringConstraints(min_length=1, max_length=50, strip_whitespace=True)
    ]

    new_role: Literal[
        "EMPLOYEE",
        "MANAGER",
        "ADMIN",
        "SECURITY_ADMIN"
    ]
