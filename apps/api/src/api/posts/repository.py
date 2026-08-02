from sqlalchemy.orm import Session

from database.entities.post import Post


class PostRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, post: Post) -> Post:
        self._session.add(post)
        self._session.flush()
        return post
