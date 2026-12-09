"""回归测试：写入数据库的 datetime 必须带时区信息。

背景
----
api-data 流水线写库时报错：

    ValueError: Datetime values must have timezone information.
    Use datetime.now(timezone.utc), or annotate the field with NaiveDatetime
    for naive storage.
    [SQL: INSERT INTO activity (id, name, start_time, end_time, ...) ...]

ORM 中「带时区」的 datetime 列（``datetime`` 注解）要求绑定值为 aware
datetime，而 ``ActivityAnalyzer`` / ``PeakSeasonAnalyzer`` 原先直接用
``datetime.strptime`` 解析，得到的是 naive datetime，因此写库失败。

本文件固定住三个不变式：

1. ``parse_unity_datetime`` 始终返回带 ``CN_TZ`` 时区的 datetime；
2. ``24:00:00``（当天结束）能正确解析为次日 ``00:00:00``；
3. 上述分析器的输出可直接写入数据库（写入 ORM + commit 不报时区错误）。
"""

from datetime import datetime, timedelta

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  导入以注册全部 SQLModel 表定义
from seerapi_models.activity import ActivityORM
from seerapi_models.peak import PeakSeasonORM
from solaris.analyze.analyzers.activity import ActivityAnalyzer
from solaris.analyze.analyzers.peak import PeakSeasonAnalyzer
from solaris.utils import CN_TZ, parse_unity_datetime

# --- 分析器输入数据（结构同 parser 输出的 JSON） ---

ACTIVITY_CENTER_DATA = {
    'ActivityCenter.json': {
        'item': [
            {
                'Go': 0,
                'args': '',
                'beginning': '2023_01_13 00:00:00',
                'channel': 0,
                'ending': '2023_02_10 00:00:00',
                'helptips': 0,
                'iOSreviewshow': 0,
                'id': 2,
                'isShow': 0,
                'labelName': '假期签到',
                'name': '',
                'redbadge': 0,
                'signType': 0,
                'sorting': 9,
                'type': 1,
            },
            {
                'Go': 0,
                'args': '',
                'beginning': '',
                'channel': 0,
                'ending': '',
                'helptips': 0,
                'iOSreviewshow': 0,
                'id': 3,
                'isShow': 1,
                'labelName': '常驻活动',
                'name': '',
                'redbadge': 0,
                'signType': 0,
                'sorting': 1,
                'type': 1,
            },
            {
                # 真实线上数据：结束时间使用 ``24:00:00``（当天结束）
                'Go': 445,
                'args': 'Assets/Game/UI/ugcbanner1016/ugcbanner1016.prefab',
                'beginning': '2026_10_16 10:00:00',
                'channel': 0,
                'ending': '2026_11_05 24:00:00',
                'helptips': 0,
                'iOSreviewshow': 1,
                'id': 592,
                'isShow': 1,
                'labelName': '10万现金激励',
                'name': 'ugcbanner1016',
                'redbadge': 428,
                'signType': 0,
                'sorting': 5,
                'type': 9,
            },
        ]
    }
}

ACTIVITY_TIME_UPDATE_CONFIG_DATA = {
    'Activity_TimeUpdateConfig.json': {
        'root': {
            'item': [
                {
                    'beginning': '2024_01_01 00:00:00',
                    'ending': '2024_02_01 00:00:00',
                    'id': 1,
                    'name': '赛季',
                    'parameters1': 12,
                    'parameters2': 0,
                    'parameters3': 0,
                    'parameters4': 0,
                    'parametersDesc': '',
                }
            ]
        }
    }
}


def _make_analyzer(analyzer_cls, unity_data):
    """构造分析器实例，直接注入 unity 数据以跳过文件读取。"""
    analyzer = object.__new__(analyzer_cls)
    analyzer.data = {
        'unity': unity_data,
        'html5': {},
        'flash': {},
        'patch': {},
    }
    return analyzer


def _make_engine(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "datetime.db"}')
    SQLModel.metadata.create_all(engine)
    return engine


class TestParseUnityDatetime:
    """``parse_unity_datetime`` 行为"""

    def test_returns_aware_datetime(self):
        dt = parse_unity_datetime('2024_07_19 12:34:56')
        assert dt == datetime(2024, 7, 19, 12, 34, 56, tzinfo=CN_TZ)
        assert dt.tzinfo is not None
        assert dt.utcoffset() == timedelta(hours=8)

    def test_invalid_format_raises(self):
        with pytest.raises(ValueError, match='does not match format'):
            parse_unity_datetime('2024-07-19 12:34:56')

    def test_end_of_day_marker_rolls_to_next_day(self):
        """``24:00:00`` 表示当天结束，应解析为次日 ``00:00:00``"""
        dt = parse_unity_datetime('2026_11_05 24:00:00')
        assert dt == datetime(2026, 11, 6, tzinfo=CN_TZ)
        assert dt.utcoffset() == timedelta(hours=8)


class TestActivityAnalyzerDatetime:
    """活动开始/结束时间必须带时区，且可写入数据库"""

    def _analyze_activities(self) -> dict[int, ActivityORM]:
        engine = create_engine('sqlite://')
        try:
            SQLModel.metadata.create_all(engine)
            with Session(engine) as session:
                _make_analyzer(ActivityAnalyzer, ACTIVITY_CENTER_DATA).analyze(session)
                return {
                    obj.id: obj for obj in session.new if isinstance(obj, ActivityORM)
                }
        finally:
            engine.dispose()

    def test_times_are_timezone_aware(self):
        activities = self._analyze_activities()

        timed_activity = activities[2]
        assert timed_activity.start_time == datetime(2023, 1, 13, tzinfo=CN_TZ)
        assert timed_activity.end_time == datetime(2023, 2, 10, tzinfo=CN_TZ)
        assert timed_activity.start_time is not None
        assert timed_activity.end_time is not None
        assert timed_activity.start_time.utcoffset() == timedelta(hours=8)
        assert timed_activity.end_time.utcoffset() == timedelta(hours=8)

    def test_permanent_activity_has_no_time(self):
        activities = self._analyze_activities()

        permanent_activity = activities[3]
        assert permanent_activity.start_time is None
        assert permanent_activity.end_time is None

    def test_end_of_day_ending_is_next_day(self):
        activities = self._analyze_activities()

        activity = activities[592]
        assert activity.start_time == datetime(2026, 10, 16, 10, tzinfo=CN_TZ)
        assert activity.end_time == datetime(2026, 11, 6, tzinfo=CN_TZ)

    def test_orm_write_succeeds(self, tmp_path):
        engine = _make_engine(tmp_path)
        try:
            with Session(engine) as session:
                _make_analyzer(ActivityAnalyzer, ACTIVITY_CENTER_DATA).analyze(session)
                session.commit()

                orm_objs = {
                    obj.id: obj for obj in session.exec(select(ActivityORM)).all()
                }

            assert set(orm_objs) == {2, 3, 592}
            assert orm_objs[2].start_time is not None
            assert orm_objs[3].start_time is None
            assert orm_objs[592].end_time is not None
        finally:
            engine.dispose()


class TestPeakSeasonAnalyzerDatetime:
    """赛季开始/结束时间必须带时区，且可写入数据库"""

    def test_times_are_timezone_aware(self):
        engine = create_engine('sqlite://')
        try:
            SQLModel.metadata.create_all(engine)
            with Session(engine) as session:
                _make_analyzer(
                    PeakSeasonAnalyzer, ACTIVITY_TIME_UPDATE_CONFIG_DATA
                ).analyze(session)
                (season,) = [
                    obj for obj in session.new if isinstance(obj, PeakSeasonORM)
                ]

            assert season.start_time == datetime(2024, 1, 1, tzinfo=CN_TZ)
            assert season.end_time == datetime(2024, 2, 1, tzinfo=CN_TZ)
            assert season.start_time.utcoffset() == timedelta(hours=8)
            assert season.end_time.utcoffset() == timedelta(hours=8)
        finally:
            engine.dispose()

    def test_orm_write_succeeds(self, tmp_path):
        engine = _make_engine(tmp_path)
        try:
            with Session(engine) as session:
                _make_analyzer(
                    PeakSeasonAnalyzer, ACTIVITY_TIME_UPDATE_CONFIG_DATA
                ).analyze(session)
                session.commit()

                orm_obj = session.exec(select(PeakSeasonORM)).one()

            assert orm_obj.start_time is not None
            assert orm_obj.end_time is not None
        finally:
            engine.dispose()
