use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Default, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Language {
    #[default]
    System,
    En,
    Ja,
}

impl Language {
    pub fn japanese(self) -> bool {
        match self {
            Self::Ja => true,
            Self::En => false,
            Self::System => sys_locale::get_locale().is_some_and(|locale| {
                locale
                    .split(['-', '_'])
                    .next()
                    .is_some_and(|part| part.eq_ignore_ascii_case("ja"))
            }),
        }
    }

    pub fn label(self, english: &'static str, japanese: &'static str) -> &'static str {
        if self.japanese() { japanese } else { english }
    }
}
