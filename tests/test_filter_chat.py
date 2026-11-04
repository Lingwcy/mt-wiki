import unittest

from scripts.filter_chat import content_reason, spam_intervals


def row(day, seconds, user='player', message='普通聊天'):
    time = f'{seconds // 3600:02}:{seconds % 3600 // 60:02}:{seconds % 60:02}'
    return [day, time, '生存', '', user, '>', message]


class ChatFilterTests(unittest.TestCase):
    def test_long_messages_and_game_numbers_are_not_enough_to_filter(self):
        message = '这是普通聊天' * 12 + '，坐标 123456'
        rows = [row('2026-01-01', i * 100, message=message) for i in range(199)]
        self.assertEqual(spam_intervals(rows), {})
        self.assertIsNone(content_reason(message))

    def test_burst_is_limited_to_the_same_account_date_and_time(self):
        day = '2026-01-01'
        burst = [row(day, 3600 + i * 2) for i in range(200)]
        rows = burst + [row(day, 100), row(day, 8000), row(day, 3600, 'other')]
        intervals = spam_intervals(rows)
        self.assertNotIn((day, 'other'), intervals)
        start, end = intervals[(day, 'player')][0]
        self.assertGreater(start, 100)
        self.assertLess(end, 8000)
        self.assertLessEqual(start, 3600)
        self.assertGreaterEqual(end, 3998)

    def test_under_daily_threshold_is_not_a_burst(self):
        rows = [row('2026-01-01', 3600 + i * 2) for i in range(199)]
        self.assertEqual(spam_intervals(rows), {})

    def test_clear_privacy_and_known_abuse_are_separate_from_burst(self):
        self.assertIsNone(content_reason('请输入身份证号进行认证'))
        self.assertEqual(content_reason('打我电话13800138000'), '疑似个人信息')
        self.assertEqual(content_reason('大哥大嫂过年好测试我是你爹你是我儿'),
                         '已识别隐私泄露刷屏模板')


if __name__ == '__main__':
    unittest.main()
