from api.posts.repository import PostRepository
from database.entities.post import Post
from database.session import session_scope


class PostService:
    def create_post(self, title: str, content: str) -> Post:
        with session_scope() as session:
            repository = PostRepository(session)
            return repository.add(Post(title=title, content=content))
