(() => {
    document.querySelectorAll('[data-password-toggle]').forEach((button) => {
        const inputs = button.dataset.passwordToggle.split(',').map((id) => document.getElementById(id));
        if (inputs.some((input) => !input)) return;
        button.hidden = false;
        button.addEventListener('click', () => {
            const show = inputs[0].type === 'password';
            inputs.forEach((input) => { input.type = show ? 'text' : 'password'; });
            button.setAttribute('aria-pressed', String(show));
            button.textContent = inputs.length > 1
                ? (show ? 'Şifreleri gizle' : 'Şifreleri göster')
                : (show ? 'Şifreyi gizle' : 'Şifreyi göster');
        });
    });

    const registration = document.querySelector('[data-registration-form]');
    if (registration) {
        const password = registration.elements.password1;
        const confirmation = registration.elements.password2;
        const checkMatch = () => {
            confirmation.setCustomValidity(confirmation.value && password.value !== confirmation.value ? 'Şifreler eşleşmiyor.' : '');
        };
        password.addEventListener('input', checkMatch);
        confirmation.addEventListener('input', checkMatch);
        const descriptions = {
            STUDENT: 'İş ve staj fırsatlarını takip etmek için öğrenci üyeliği talep ediyorsun. Talebin yönetici tarafından değerlendirilecek.',
            ALUMNI: 'Mezun ağına katılmak ve kariyer fırsatları paylaşmak için mezun üyeliği talep ediyorsun. Talebin yönetici tarafından değerlendirilecek.',
            ACADEMIC: 'Üniversite haberlerini toplulukla paylaşmak için akademisyen üyeliği talep ediyorsun. Talebin yönetici tarafından değerlendirilecek.',
        };
        const updateMembershipHelp = () => {
            const selected = registration.querySelector('[name="requested_role"]:checked');
            if (selected) document.getElementById('membership-help').textContent = descriptions[selected.value];
        };
        registration.querySelectorAll('[name="requested_role"]').forEach((input) => input.addEventListener('change', updateMembershipHelp));
        updateMembershipHelp();
    }

    document.querySelectorAll('.auth-form').forEach((form) => {
        const button = form.querySelector('[data-submit-button]');
        if (!button) return;
        const label = button.textContent;
        form.addEventListener('submit', () => {
            button.disabled = true;
            button.textContent = 'İşleniyor…';
            form.setAttribute('aria-busy', 'true');
        });
        window.addEventListener('pageshow', () => {
            button.disabled = false;
            button.textContent = label;
            form.removeAttribute('aria-busy');
        });
    });
    document.querySelector('[data-form-errors]')?.focus();
})();
