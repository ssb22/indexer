import rtfuc

def test_rtfuc_uc_transitions():
    assert rtfuc.rtfuc(br"{\rtf1\ansi\uc1\u233?}") == br"{\rtf1\ansi\u233e}"
    assert rtfuc.rtfuc(br"{\rtf1\ansi\uc2\u233\'e9?}") == br"{\rtf1\ansi\uc2\u233\'e9?}"
    assert rtfuc.rtfuc(br"{\rtf1\ansi\uc2\u233??\uc2\u233??\uc1\u233?}") == br"{\rtf1\ansi\uc2\u233??\u233??\uc1\u233e}"
    assert rtfuc.rtfuc(br"{\rtf1\ansi\uc0\u233 \uc0\u65 \uc1\u233?}") == br"{\rtf1\ansi\uc0\u233 A \uc1\u233e}"
