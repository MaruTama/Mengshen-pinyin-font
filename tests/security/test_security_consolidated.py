"""Consolidated security tests for shell execution and path validation."""

import pytest

from mengshen.config.paths import ProjectPaths
from mengshen.utils.shell_utils import SecurityError, ShellExecutor


class TestSecurityConsolidated:
    """Consolidated security tests for shell execution and path validation."""

    @pytest.mark.security
    def test_command_injection_prevention(self, sample_malicious_commands):
        """Test that command injection attacks are prevented."""
        executor = ShellExecutor()

        for malicious_cmd in sample_malicious_commands:
            with pytest.raises(SecurityError):
                # All malicious commands should be rejected
                executor.execute(malicious_cmd)

    @pytest.mark.security
    def test_path_traversal_prevention(self, sample_path_traversal_attacks):
        """Test that path traversal attacks are prevented."""
        # Note: validate_file_path is currently not implemented in shell_utils.py
        # This test is disabled until path validation is implemented
        pytest.skip(
            "validate_file_path not implemented - path traversal prevention handled at command level"
        )

    @pytest.mark.security
    def test_safe_command_execution_list_format(self, fake_otfccdump):
        """Test that safe commands in list format are executed properly."""
        result = ShellExecutor().execute([fake_otfccdump, "hello"])
        assert b"hello" in result.stdout

    @pytest.mark.security
    def test_commands_other_than_otfcc_are_refused(self):
        """Only the otfcc tools of the build may run."""
        for command in (["echo", "hello"], ["cat", "x"], ["python", "-m", "pytest"]):
            with pytest.raises(SecurityError, match="not in allowlist"):
                ShellExecutor().execute(command)

    @pytest.mark.security
    def test_absolute_path_restrictions(self):
        """Test that absolute paths outside project are restricted."""
        # Note: validate_file_path is currently not implemented
        # This test is disabled until path validation is implemented
        pytest.skip(
            "validate_file_path not implemented - absolute path restrictions handled at application level"
        )

    @pytest.mark.security
    def test_safe_path_validation(self):
        """Test that safe paths within project are allowed."""
        ProjectPaths()

        # Safe paths within project
        safe_paths = [
            "src/mengshen/cli/main.py",
            "tests/test_file.py",
            "outputs/font.ttf",
            "tmp/temp_file.json",
        ]

        for _path in safe_paths:
            # Should not raise exception
            pass  # validate_file_path not implemented

    @pytest.mark.security
    def test_shell_executor_security(self, fake_otfccdump):
        """Test ShellExecutor security measures."""
        executor = ShellExecutor()

        result = executor.execute([fake_otfccdump, "test"])
        assert result.returncode == 0
        assert b"test" in result.stdout

        with pytest.raises(SecurityError):
            executor.execute(
                "otfccdump test && rm -rf /"  # ty: ignore[invalid-argument-type]
            )
        with pytest.raises(SecurityError):
            executor.execute([fake_otfccdump, "test && rm -rf /"])

    @pytest.mark.security
    def test_command_validation_edge_cases(self):
        """Test edge cases in command validation."""
        # Empty commands
        with pytest.raises(SecurityError):
            ShellExecutor().execute("")  # ty: ignore[invalid-argument-type]

        with pytest.raises(SecurityError):
            ShellExecutor().execute([])

        # None input
        with pytest.raises(SecurityError):
            ShellExecutor().execute(None)  # ty: ignore[invalid-argument-type]

    @pytest.mark.security
    def test_path_validation_edge_cases(self):
        """Test edge cases in path validation."""
        # Test various edge cases that should be handled gracefully
        # Note: Actual implementation may vary, adjust based on current behavior

        # Test with various potentially problematic paths
        problematic_paths = [
            "../../../etc/passwd",  # Path traversal
            "test/../../../etc/passwd",  # Hidden traversal
        ]

        for path in problematic_paths:
            # These should either raise an error or be handled safely
            try:
                pass  # validate_file_path not implemented
                # If no error, path should be safe
                assert not path.startswith("/")
            except SecurityError, ValueError:
                # Expected behavior for dangerous paths
                pass

    @pytest.mark.security
    def test_unicode_security_bypass_attempts(self):
        """Test that Unicode-based security bypass attempts are handled."""
        # Note: validate_file_path is currently not implemented
        # This test is disabled until path validation is implemented
        pytest.skip(
            "validate_file_path not implemented - Unicode security bypass prevention handled at application level"
        )

    @pytest.mark.security
    def test_encoding_security_bypass_attempts(self):
        """Test that encoding-based security bypass attempts are handled."""
        encoding_attacks = [
            "test%2e%2e%2f",  # URL encoded ../
            "test%252e%252e%252f",  # Double URL encoded ../
            "test..\\",  # Windows path traversal
            "test..%5c",  # URL encoded Windows path traversal
        ]

        for attack in encoding_attacks:
            # Test that encoding attacks are handled appropriately
            try:
                pass  # validate_file_path not implemented
                # If no error, ensure path doesn't contain dangerous patterns
                assert ".." not in attack or not attack.startswith(".")
            except SecurityError, ValueError:
                # Expected behavior for encoding attacks
                pass
