"""Negative controls for the symbol audit; integration uses the ARM compiler outputs."""
from unittest import TestCase, main
from check_partitions import audit, GROUPS


def signature(msg):
    owner = 'std_msgs' if msg == 'String' else 'drdds'
    return ('std::shared_ptr<rclcpp::Subscription<...> > '
            f'rclcpp::Node::create_subscription<{owner}::msg::{msg}_<std::allocator<void> >, '
            'std::_Bind<...> >(...)')


def fixture():
    table = {}
    calls = []
    for file, msgs in GROUPS.items():
        table[file] = '\n'.join('0000000000000000 W ' + signature(m) for m in msgs)
        calls.extend('                 U ' + signature(m) for m in msgs)
    table['unity_0_cxx.cxx.o'] = '\n'.join(calls)
    return table


class Symbols(TestCase):
    def test_all(self):
        audit(fixture())

    def test_names(self):
        for obj in fixture():
            with self.subTest(obj=obj):
                t = fixture()
                del t[obj]
                with self.assertRaises(ValueError):
                    audit(t)

    def test_body(self):
        for obj, text in fixture().items():
            for change in ('', text+'\n'+text, text.replace('msg::','msg::Other')):
                t = fixture()
                t[obj] = change
                with self.assertRaises(ValueError):
                    audit(t)

    def test_moved(self):
        t = fixture()
        t['commands.cpp.o'], t['auxiliary.cpp.o'] = t['auxiliary.cpp.o'], t['commands.cpp.o']
        with self.assertRaises(ValueError):
            audit(t)

    def test_second_emission(self):
        t = fixture()
        t['unity_0_cxx.cxx.o'] += '\n' + t['commands.cpp.o']
        with self.assertRaises(ValueError):
            audit(t)


if __name__ == '__main__':
    main()
