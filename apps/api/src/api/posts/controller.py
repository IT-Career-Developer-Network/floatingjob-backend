from http import HTTPStatus

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router

from api.posts.schemas import CreatePostRequest, PostResponse
from api.posts.service import PostService

router = Router()  # type: ignore[no-untyped-call]
_service = PostService()


@router.post("/posts")
def create_post(body: CreatePostRequest) -> Response[PostResponse]:
    post = _service.create_post(title=body.title, content=body.content)
    return Response(
        status_code=HTTPStatus.CREATED,
        content_type=content_types.APPLICATION_JSON,
        body=PostResponse.model_validate(post),
    )
