let purchaseInProgress = false;
let loadingProgress = 0;
let loadingSteps = 4;
// Инициализация Telegram Web App
const tg = window.Telegram?.WebApp || {
    expand: () => console.log('Telegram Web App expanded'),
    showAlert: (message) => {
        if (window.Telegram?.WebApp?.showAlert) {
            window.Telegram.WebApp.showAlert(message);
        } else {
            alert(message);
        }
    },
    showConfirm: (message, callback) => {
        if (window.Telegram?.WebApp?.showConfirm) {
            window.Telegram.WebApp.showConfirm(message, callback);
        } else {
            if (confirm(message)) callback('yes');
            else callback('no');
        }
    }
};

// API базовый URL
const API_BASE = 'https://carsharedeli.ru/api';

let currentModal = null;
let isModalOpen = false;
// Состояние приложения
// Состояние приложения
let state = {
    currentPage: 'dashboard',
    activeTab: 'info',
    userBalance: 0,
    userData: null,
    userCars: 0,
    totalCars: 0,
    activeFilter: 'all',
    currentCarId: null,
    lastCarSource: null,
    incomeCalculated: false,
    availableIncome: 0,
    hasAvailableIncome: false,
    financialTransactions: [],
    allTransactions: [],
    financialOffset: 0,
    allTransactionsOffset: 0,
    hasMoreFinancial: true,
    hasMoreAllTransactions: true,
    referralStats: null,
    referralLink: null,
    catalogCars: [],
    myCars: [],
    recentActivities: [],
    userStats: null
}; // ← ТОЛЬКО ОДИН закрывающий фигурный скобка

// Обновите функцию handleSwipeBack() для лучшей обработки вкладок
function handleSwipeBack() {
    // Определяем текущую страницу и решаем можно ли вернуться назад
    switch (state.currentPage) {
        case 'car-details':
            console.log('↩️ Swipe back from car details');
            goBack();
            break;

        case 'catalog':
            console.log('↩️ Swipe back from catalog to dashboard');
            showPage('dashboard');
            break;

        case 'wallet':
            console.log('↩️ Swipe back from wallet to dashboard');
            showPage('dashboard');
            break;

        case 'profile':
            console.log('↩️ Swipe back from profile to dashboard');
            showPage('dashboard');
            break;

        case 'dashboard':
            if (state.activeTab === 'fleet') {
                console.log('↩️ Swipe back from fleet to info tab');

                // Анимация переключения вкладок
                const fleetContent = document.getElementById('fleet-content');
                const infoContent = document.getElementById('info-content');

                if (fleetContent && infoContent) {
                    fleetContent.style.transform = 'translateX(-20px)';
                    fleetContent.style.opacity = '0.8';

                    setTimeout(() => {
                        switchTab('info');
                        fleetContent.style.transform = '';
                        fleetContent.style.opacity = '';
                    }, 150);
                } else {
                    switchTab('info');
                }
            }
            break;

        default:
            console.log('❌ No swipe back action for page:', state.currentPage);
    }
}

function getCarInvestmentDays(car) {
    // Если уже есть в данных
    if (car.investment_days && car.investment_days > 0) {
        return car.investment_days;
    }
    
    // Ищем в каталоге по car_id
    if (car.car_id && state.catalogCars) {
        const catalogCar = state.catalogCars.find(c => c.id === car.car_id);
        if (catalogCar && catalogCar.investment_days) {
            return catalogCar.investment_days;
        }
    }
    
    // Определяем по имени (fallback)
    const name = car.name || '';
    if (name.includes('Kia')) return 20;
    else if (name.includes('Mazda')) return 25;
    else if (name.includes('Audi')) return 25;
    else if (name.includes('Toyota Corolla')) return 30;
    else if (name.includes('BMW')) return 40;
    else if (name.includes('Toyota Camry')) return 40;
    else if (name.includes('Mercedes')) return 50;
    else if (name.includes('Porsche')) return 50;
    
    return 30; // дефолтное значение
}

// Инициализация приложения
async function initializeApp() {
    try {
        console.log('🚀 Starting app initialization...');

        // Проверяем реферальные параметры СРАЗУ при запуске
        checkAndProcessReferral();
        
        // Шаг 1: Инициализация Telegram Web App
        updateLoadingProgress(1);
        console.log('✅ Step 1: Telegram Web App initialized');

        if (window.Telegram?.WebApp) {
            tg.expand();
            displayTelegramUserInfo();
            startIncomeChecker();
        }

        // Шаг 2: Инициализация обработчиков свайпов
        updateLoadingProgress(2);
        console.log('✅ Step 2: Swipe handlers initialized');

        // Шаг 2: Загрузка пользователя и баланса
        updateLoadingProgress(2);
        const tgUser = Telegram?.WebApp?.initDataUnsafe?.user;
        if (tgUser) {
            let userData = await apiGetUser(tgUser.id);
            if (!userData) {
                userData = await apiCreateUser(tgUser.id, tgUser.username, tgUser.first_name, tgUser.last_name);
            }
            state.userData = userData;

            if (userData.balance !== undefined) {
                state.userBalance = userData.balance;
            }
        }
        console.log('✅ Step 2: User data loaded');

        // Шаг 3: Загрузка каталога автомобилей
        updateLoadingProgress(3);
        state.catalogCars = await apiGetCars();
        state.totalCars = 8;
        console.log('✅ Step 3: Catalog loaded');

        // ДОБАВЬТЕ ПРОВЕРКУ ДАННЫХ
        console.log('📊 Catalog cars loaded:', state.catalogCars.length);
        state.catalogCars.forEach(car => {
            if (!car.yield_rate) {
                console.warn(`⚠️ Car ${car.name} has no yield_rate, using default`);
                // Устанавливаем дефолтные значения на основе имени
                if (car.name.includes('Kia')) car.yield_rate = 3;
                else if (car.name.includes('Mazda')) car.yield_rate = 4;
                else if (car.name.includes('Audi')) car.yield_rate = 4.5;
                else if (car.name.includes('Toyota Corolla')) car.yield_rate = 5;
                else if (car.name.includes('BMW')) car.yield_rate = 5.5;
                else if (car.name.includes('Toyota Camry')) car.yield_rate = 6;
                else if (car.name.includes('Mercedes')) car.yield_rate = 6.5;
                else if (car.name.includes('Porsche')) car.yield_rate = 7;
                else car.yield_rate = 1;
            }
            
            if (!car.investment_days) {
                // Устанавливаем дефолтные сроки
                if (car.name.includes('Kia')) car.investment_days = 20;
                else if (car.name.includes('Mazda')) car.investment_days = 25;
                else if (car.name.includes('Audi')) car.investment_days = 25;
                else if (car.name.includes('Toyota Corolla')) car.investment_days = 30;
                else if (car.name.includes('BMW')) car.investment_days = 40;
                else if (car.name.includes('Toyota Camry')) car.investment_days = 40;
                else if (car.name.includes('Mercedes')) car.investment_days = 50;
                else if (car.name.includes('Porsche')) car.investment_days = 50;
                else car.investment_days = 30;
            }
        });
        
        state.totalCars = 8;
        console.log('✅ Step 3: Catalog loaded');

        // Шаг 4: Загрузка ВСЕХ данных пользователя ПАРАЛЛЕЛЬНО
        updateLoadingProgress(4);
        if (state.userData) {
            // Загружаем все данные параллельно для скорости
            await Promise.all([
                loadUserStats(),
                loadUserCars(),
                loadUserTransactions(), // Транзакции загружаются сразу
                checkAvailableIncome(),
                loadReferralData()
            ]);
        }
        console.log('✅ Step 4: User data loaded');

        // Шаг 5: Предзагрузка изображений
        updateLoadingProgress(5);
        await preloadImages();
        console.log('✅ Step 5: Images preloaded');

        // Шаг 6: Завершение
        updateLoadingProgress(6);
        console.log('✅ Step 6: Loading complete');

        // Скрываем экран загрузки и показываем готовый интерфейс
        setTimeout(() => {
            console.log('🎉 Showing main interface');
            hideLoadingScreen();

            updateAllInterfaces();
            initializeInfoToggles();
            updateCatalogContent();

        }, 500);

    } catch (error) {
        console.error('💥 Init error:', error);
        // Показываем приложение даже при ошибке
        hideLoadingScreen();
        showAlert('Ошибка загрузки');
        updateAllInterfaces();
    }
}

// Функция для отладки - проверяем элементы DOM
function checkLoadingElements() {
    const progressBar = document.getElementById('loadingProgress');
    const percentageElement = document.getElementById('loadingPercentage');

    console.log('🔍 Checking loading elements:');
    console.log('Progress bar:', progressBar);
    console.log('Percentage element:', percentageElement);

    if (progressBar) {
        console.log('Progress bar style:', progressBar.style.width);
    }

    if (percentageElement) {
        console.log('Percentage text:', percentageElement.textContent);
    }
}

// Функция скрытия экрана загрузки
function hideLoadingScreen() {
    const loadingScreen = document.getElementById('loadingScreen');
    const app = document.getElementById('app');

    if (loadingScreen) {
        loadingScreen.style.display = 'none';
    }

    if (app) {
        app.style.display = 'block';
    }

    showPage('dashboard');
}

// Функция предзагрузки изображений (упрощенная)
function preloadImages() {
    return new Promise((resolve) => {
        const images = state.catalogCars?.map(car => getCarImage(car)) || [];
        let loadedCount = 0;
        const totalImages = images.length;

        if (totalImages === 0) {
            resolve();
            return;
        }

        images.forEach(src => {
            const img = new Image();
            img.onload = img.onerror = () => {
                loadedCount++;
                if (loadedCount === totalImages) {
                    resolve();
                }
            };
            img.src = src;
        });
    });
}

// ПРОСТАЯ И НАДЕЖНАЯ СИСТЕМА ПОКУПКИ
function initializeSimplePurchaseSystem() {
    console.log('🔄 Initializing DIRECT purchase system...');

    // Вешаем один обработчик на весь контейнер каталога
    const carsGrid = document.getElementById('cars-grid');
    if (carsGrid) {
        carsGrid.addEventListener('click', function(event) {
            const target = event.target;
            console.log('🎯 Click detected on:', target.className, target.tagName);

            // Обработка кнопок покупки в каталоге
            if (target.classList.contains('buy-btn') && !target.classList.contains('disabled')) {
                console.log('🎯 BUY BUTTON CLICKED!');
                event.preventDefault();
                event.stopPropagation();
                event.stopImmediatePropagation();

                const carCard = target.closest('.car-card');
                if (carCard) {
                    const carId = parseInt(carCard.getAttribute('data-car-id'));
                    console.log('🚗 Car ID from data attribute:', carId);
                    if (carId) {
                        handleDirectPurchase(carId);
                    }
                }
                return false;
            }
        }, true);
    } else {
        console.log('❌ cars-grid not found, retrying...');
        setTimeout(initializeSimplePurchaseSystem, 1000);
    }
}

async function checkAvailableIncome() {
    try {
        if (!state.userData) return;

        const response = await fetch(`${API_BASE}/user/available-income?telegram_id=${state.userData.telegram_id}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.error) {
            console.error('API error:', data.error);
            return;
        }

        if (data.available_income !== undefined) {
            state.availableIncome = data.available_income;
            state.hasAvailableIncome = data.has_income || data.available_income > 0; // fallback
            state.incomeDetails = data.income_details || [];

            updateClaimIncomeButton();

            // Показываем отладочную информацию в консоли
            if (state.hasAvailableIncome && state.availableIncome > 0) {
                console.log(`💰 Накопленный доход: $${state.availableIncome.toFixed(2)}`);
                if (state.incomeDetails && Array.isArray(state.incomeDetails)) {
                    state.incomeDetails.forEach(detail => {
                        const days = detail.days_calculated || 0;
                        const yieldRate = detail.yield_rate || 0;
            
                        if (days) {
                            console.log(`   - ${detail.car_name}: $${detail.income.toFixed(2)} за ${days} дней (${yieldRate}% в день)`);
                        } else {
                            console.log(`   - ${detail.car_name}: $${detail.income.toFixed(2)}`);
                        }
                    });
                }
            }
        }
    } catch (error) {
        console.error('Error checking available income:', error);
        // При ошибке показываем кнопку как неактивную
        state.hasAvailableIncome = false;
        updateClaimIncomeButton();
    }
}

// Функция обновления прогресса загрузки
function updateLoadingProgress(step, message, submessage = '') {
    loadingProgress = (step / loadingSteps) * 100;

    const progressBar = document.getElementById('loadingProgress');
    const loadingText = document.getElementById('loadingText');
    const loadingSubtext = document.getElementById('loadingSubtext');

    if (progressBar) progressBar.style.width = `${loadingProgress}%`;
    if (loadingText) loadingText.textContent = message;
    if (loadingSubtext && submessage) loadingSubtext.textContent = submessage;

    // Обновляем статистику
    updateLoadingStats();
}

// Функция скрытия экрана загрузки
function hideLoadingScreen() {
    const loadingScreen = document.getElementById('loadingScreen');
    if (loadingScreen) {
        loadingScreen.classList.add('hidden');

        // Полностью удаляем экран загрузки через время
        setTimeout(() => {
            if (loadingScreen.parentNode) {
                loadingScreen.parentNode.removeChild(loadingScreen);
            }

            // Показываем основное приложение
            const app = document.getElementById('app');
            if (app) {
                app.style.display = 'block';
            }
        }, 500);
    }
}


// Функция обновления статистики на экране загрузки
function updateLoadingStats() {
    const carsElement = document.getElementById('loadingCars');
    const usersElement = document.getElementById('loadingUsers');
    const incomeElement = document.getElementById('loadingIncome');

    if (carsElement) carsElement.textContent = state.catalogCars?.length || '3';
    if (usersElement) usersElement.textContent = '1.2K'; // Статичная статистика
    if (incomeElement) incomeElement.textContent = '$45K'; // Статичная статистика
}

// Функция обновления кнопки
function updateClaimIncomeButton() {
    const claimBtn = document.getElementById('claimIncomeBtn');
    if (!claimBtn) return;

    if (state.hasAvailableIncome && state.availableIncome > 0) {
        claimBtn.disabled = false;
        claimBtn.style.background = '#FFFFFF';
        claimBtn.style.color = '#000000';
        claimBtn.style.cursor = 'pointer';
        
        // УБЕДИТЕСЬ, что tooltip правильно формируется
        let tooltipText = 'Накопленный доход:\n';
        if (state.incomeDetails && Array.isArray(state.incomeDetails)) {
            state.incomeDetails.forEach(detail => {
                const days = detail.days_calculated || 0;
                tooltipText += `${detail.car_name}: $${detail.income.toFixed(2)} (${days} дней)\n`;
            });
        }
        
        claimBtn.title = tooltipText;
        claimBtn.innerHTML = `Получить прибыль ($${state.availableIncome.toFixed(2)})`;
    } else {
        claimBtn.disabled = true;
        claimBtn.style.background = '#666666';
        claimBtn.style.color = '#999999';
        claimBtn.style.cursor = 'not-allowed';
        claimBtn.title = 'Нет доступного дохода';
        claimBtn.innerHTML = 'Получить прибыль';
    }
}

// Функция для получения прибыли
async function claimIncome() {
    if (!state.hasAvailableIncome || !state.userData) {
        showAlert('Нет доступной прибыли для получения');
        return;
    }

    try {
        console.log('🔄 Starting income claim process...');
        showAlert('🔄 Начисление прибыли...');

        const response = await fetch(`${API_BASE}/user/claim-income`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                telegram_id: state.userData.telegram_id
            })
        });

        console.log('📨 Response status:', response.status);

        const result = await response.json();
        console.log('📦 Claim income result:', result);

        if (result.success) {
            // Обновляем баланс
            state.userBalance = result.new_balance;
            state.hasAvailableIncome = false;
            state.availableIncome = 0;

            // Обновляем интерфейс
            updateUI();
            updateClaimIncomeButton();

            showAlert(`✅ Прибыль $${result.amount.toFixed(2)} начислена на баланс!`);

            // Перезагружаем данные
            setTimeout(() => {
                loadRealUserData();
            }, 1000);
        } else {
            console.error('❌ Claim income failed:', result.message);
            showAlert(result.message || 'Ошибка при начислении прибыли');
        }

    } catch (error) {
        console.error('💥 Error claiming income:', error);
        showAlert('Ошибка при получении прибыли: ' + error.message);
    }
}

// ОСНОВНАЯ ФУНКЦИЯ ПОКУПКИ
async function handleSimplePurchase(carId) {
    console.log('🛒 STARTING PURCHASE FOR CAR:', carId);
    console.log('📊 Current state:', {
        userData: !!state.userData,
        userBalance: state.userBalance,
        userCars: state.userCars
    });

    if (purchaseInProgress) {
        console.log('⚠️ Purchase already in progress');
        return;
    }

    purchaseInProgress = true;

    try {
        // Проверка пользователя
        if (!state.userData) {
            console.log('❌ No user data');
            showAlert('❌ Пользователь не найден');
            return;
        }

        // Поиск автомобиля
        const car = state.catalogCars.find(c => c.id === carId);
        if (!car) {
            console.log('❌ Car not found in catalog');
            showAlert('❌ Автомобиль не найден');
            return;
        }

        console.log('🚗 Car found:', car.name, 'Price:', car.price);

        // Проверка владения
        const alreadyOwned = state.myCars.find(c => c.car_id === carId && c.is_active);
        if (alreadyOwned) {
            console.log('❌ Car already owned');
            showAlert('❌ Вы уже владеете этим автомобилем');
            return;
        }

        // Проверка баланса
        if (state.userBalance < car.price) {
            console.log('❌ Insufficient funds:', state.userBalance, '<', car.price);
            showAlert('❌ Недостаточно средств');
            showPage('wallet');
            return;
        }

        // Подтверждение покупки
        const confirmMessage = `Купить ${car.name} за $${car.price}?\n\nЕжедневный доход: $${(car.price * 0.01).toFixed(2)}`;
        const userConfirmed = await showSimpleConfirm(confirmMessage);

        if (!userConfirmed) {
            console.log('❌ Purchase cancelled by user');
            return;
        }

        // Блокируем кнопку
        const buyButton = document.querySelector(`.car-card[data-car-id="${carId}"] .buy-btn`);
        if (buyButton) {
            buyButton.textContent = 'Покупка...';
            buyButton.style.opacity = '0.6';
            buyButton.disabled = true;
        }

        // Выполняем покупку через API
        console.log('💰 Calling API purchase...');
        const result = await apiPurchaseCar(state.userData.id, car.id);
        console.log('📦 API Response:', result);
         // В функции completeSimplePurchase после добавления автомобиля:
        state.myCars.push(newCar);
        state.userCars = state.myCars.length;

        // НЕМЕДЛЕННО обновляем кнопку
        updatePurchaseButton(car.id);
        updateAllInterfaces();

        if (result && result.success) {
            await completeSimplePurchase(car);
        } else {
            const errorMsg = result?.error || 'Ошибка сервера';
            console.error('❌ Purchase failed:', errorMsg);
            showAlert(`❌ Ошибка: ${errorMsg}`);

            // Разблокируем кнопку при ошибке
            if (buyButton) {
                buyButton.textContent = 'Купить';
                buyButton.style.opacity = '1';
                buyButton.disabled = false;
            }
        }

    } catch (error) {
        console.error('💥 Purchase error:', error);
        showAlert('❌ Ошибка при покупке');
    } finally {
        purchaseInProgress = false;
    }
}

async function loadReferralData() {
    try {
        if (!state.userData) return;

        // Загружаем реферальную статистику
        const stats = await apiGetReferralStats(state.userData.telegram_id);
        if (stats) {
            state.referralStats = stats;
        }

        // Загружаем реферальную ссылку
        const link = await apiGetReferralLink(state.userData.telegram_id);
        if (link) {
            state.referralLink = link;
        }

        // Обновляем интерфейс если мы на странице рефералов
        if (state.currentPage === 'referrals') {
            updateReferralsContent();
        }
    } catch (error) {
        console.error('Error loading referral data:', error);
    }
}

// API функции
async function apiGetReferralStats(telegramId) {
    try {
        const response = await fetch(`${API_BASE}/referral/stats?telegram_id=${telegramId}`);
        const data = await response.json();
        return data.stats;
    } catch (error) {
        console.error('Error getting referral stats:', error);
        return null;
    }
}

async function apiGetReferralLink(telegramId) {
    try {
        const response = await fetch(`${API_BASE}/referral/link?telegram_id=${telegramId}`);
        const data = await response.json();
        return data.link;
    } catch (error) {
        console.error('Error getting referral link:', error);
        return null;
    }
}

// Функция обновления контента реферальной страницы
function updateReferralsContent() {
    if (state.currentPage !== 'referrals') return;

    // Обновляем статистику
    if (state.referralStats) {
        document.getElementById('total-referrals').textContent = state.referralStats.total_referrals;
        document.getElementById('active-referrals').textContent = state.referralStats.referrals_with_purchases;
        document.getElementById('referral-earnings').textContent = `$${state.referralStats.total_earnings.toFixed(2)}`;
        document.getElementById('referral-percentage').textContent = `${state.referralStats.current_percentage}%`;

        // Обновляем список рефералов
        updateReferralList();
    }

    // Обновляем ссылку (теперь копируется при клике на саму ссылку)
    const referralLinkTextElement = document.getElementById('referral-link-text');
    if (referralLinkTextElement && state.referralLink) {
        referralLinkTextElement.textContent = state.referralLink;

        // Добавляем обработчик клика для копирования
        referralLinkTextElement.style.cursor = 'pointer';
        referralLinkTextElement.title = 'Нажмите для копирования';

        // Убираем старый обработчик и добавляем новый
        referralLinkTextElement.onclick = null;
        referralLinkTextElement.addEventListener('click', function() {
            copyReferralLink();
        });
    }
}


// Функция обновления списка рефералов
function updateReferralList() {
    const referralList = document.getElementById('referral-list');
    if (!referralList || !state.referralStats) return;

    const referrals = state.referralStats.recent_referrals || [];

    if (referrals.length === 0) {
        referralList.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #666;">
                <div style="font-size: 48px; margin-bottom: 16px;">👥</div>
                <div style="font-size: 16px; font-weight: 600;">У вас пока нет рефералов</div>
                <div style="font-size: 14px; margin-top: 8px;">Поделитесь ссылкой с друзьями</div>
            </div>
        `;
        return;
    }

    referralList.innerHTML = referrals.map(ref => `
        <div class="referral-item">
            <div class="referral-avatar">
                ${ref.name.charAt(0).toUpperCase()}
            </div>
            <div class="referral-details">
                <div class="referral-name">${ref.name}</div>
                <div class="referral-date">${new Date(ref.date).toLocaleDateString('ru-RU')}</div>
            </div>
            <div class="referral-status ${ref.has_purchased ? 'active' : 'inactive'}">
                ${ref.has_purchased ? 'Купил авто' : 'Ждет покупки'}
            </div>
        </div>
    `).join('');
}

// Функция копирования ссылки
function copyReferralLink() {
    if (!state.referralLink) {
        showAlert('Ссылка еще не загружена');
        return;
    }

    // Используем Clipboard API если доступен
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(state.referralLink)
            .then(() => {
                // Визуальный фидбек на самой ссылке
                const linkElement = document.getElementById('referral-link-text');
                if (linkElement) {
                    const originalColor = linkElement.style.color || '#FFFFFF';
                    linkElement.style.color = '#00FF00';
                    linkElement.title = '✅ Ссылка скопирована!';

                    setTimeout(() => {
                        linkElement.style.color = originalColor;
                        linkElement.title = 'Нажмите для копирования';
                    }, 2000);
                }

                showAlert('Ссылка скопирована в буфер обмена!');
            })
            .catch(err => {
                console.error('Ошибка копирования:', err);
                fallbackCopy(state.referralLink);
            });
    } else {
        fallbackCopy(state.referralLink);
    }
}

function fallbackCopy(text) {
    const textArea = document.createElement('textarea');
    textArea.value = text;
    document.body.appendChild(textArea);
    textArea.select();

    try {
        document.execCommand('copy');

        // Визуальный фидбек на самой ссылке
        const linkElement = document.getElementById('referral-link-text');
        if (linkElement) {
            const originalColor = linkElement.style.color || '#FFFFFF';
            linkElement.style.color = '#00FF00';
            linkElement.title = '✅ Ссылка скопирована!';

            setTimeout(() => {
                linkElement.style.color = originalColor;
                linkElement.title = 'Нажмите для копирования';
            }, 2000);
        }

        showAlert('Ссылка скопирована в буфер обмена!');
    } catch (err) {
        console.error('Ошибка копирования:', err);
        showAlert('Не удалось скопировать ссылку');
    }

    document.body.removeChild(textArea);
}

function isCarOwned(carId) {
    // Проверяем в массиве myCars используя оба возможных ключа
    return state.myCars.some(c => {
        // Унифицированная проверка: car_id или id должны совпадать
        const carIdToCheck = c.car_id !== undefined ? c.car_id : c.id;
        return carIdToCheck === carId && c.is_active;
    });
}

// Функция поделиться ссылкой
function shareReferralLink() {
    if (!state.referralLink) {
        showAlert('Ссылка еще не загружена');
        return;
    }

    const shareText = `🚗 Привет! Присоединяйся к CarShare - инвестируй в автомобили каршеринга и получай доход 1% в день!\n\nМоя реферальная ссылка: ${state.referralLink}\n\nЗарабатывай вместе со мной! 💰`;

    // Проверяем доступен ли Web Share API
    if (navigator.share) {
        navigator.share({
            title: 'CarShare - Инвестиции в автомобили',
            text: shareText,
            url: state.referralLink
        })
        .then(() => console.log('Успешная публикация'))
        .catch((error) => {
            console.error('Ошибка публикации:', error);
            copyReferralLink(); // Если не удалось поделиться, копируем
        });
    } else {
        // Если Web Share API не доступен, просто копируем
        copyReferralLink();
        showAlert('Ссылка скопирована! Отправьте ее другу в Telegram.');
    }
}

/// ЗАВЕРШЕНИЕ ПОКУПКИ
async function completeSimplePurchase(car) {
    console.log('✅ Completing purchase for:', car.name);

    try {
        // 1. Обновляем баланс
        state.userBalance -= car.price;

        // 2. Добавляем автомобиль
        const newCar = {
            id: Date.now(),
            user_id: state.userData.id,
            car_id: car.id,
            shares: 1,
            purchase_price: car.price,
            purchase_date: new Date().toISOString(),
            total_earnings: 0,
            is_active: true,
            name: car.name,
            image: car.image
        };

        state.myCars.push(newCar);
        state.userCars = state.myCars.length;

        // 3. Создаем транзакцию покупки
        const purchaseTransaction = {
            type: "purchase",
            title: `Покупка ${car.name}`,
            date: new Date().toLocaleDateString('ru-RU'),
            amount: -car.price,
            car_id: car.id
        };
        
        // Добавляем во все списки
        state.recentActivities.unshift(purchaseTransaction);
        state.allTransactions.unshift(purchaseTransaction);

        // 4. НЕМЕДЛЕННО обновляем интерфейс
        updateAllInterfaces();
        updateCatalogContent();

        // 5. Показываем успех
        showAlert(`✅ Успешно! ${car.name} куплен за $${car.price}`);

        // 6. Перезагружаем данные с сервера в фоне
        setTimeout(async () => {
            try {
                await loadRealUserData();
                console.log('✅ Data reloaded from server');
            } catch (error) {
                console.error('Error reloading data:', error);
            }
        }, 500);

    } catch (error) {
        console.error('💥 Complete purchase error:', error);
        showAlert('❌ Ошибка при завершении покупки');
    }
}

// ПРОСТАЯ ФУНКЦИЯ ПОДТВЕРЖДЕНИЯ
function showSimpleConfirm(message) {
    return new Promise((resolve) => {
        if (window.Telegram?.WebApp?.showConfirm) {
            tg.showConfirm(message, (result) => {
                resolve(result === 'yes');
            });
        } else {
            resolve(confirm(message));
        }
    });
}

// ОСТАЛЬНЫЕ ФУНКЦИИ ОСТАЮТСЯ БЕЗ ИЗМЕНЕНИЙ
// ... (все остальные функции из вашего исходного файла остаются как есть)

// Функция для отображения информации о пользователе Telegram
function displayTelegramUserInfo() {
    const tgUser = Telegram?.WebApp?.initDataUnsafe?.user;
    if (!tgUser) return;

    console.log('Displaying Telegram user info:', tgUser);

    // Обновляем username в шапке
    const usernameElement = document.getElementById('username');
    const profileUsernameElement = document.getElementById('profile-username');

    let displayName = '';

    if (tgUser.username) {
        displayName = `@${tgUser.username}`;
    } else if (tgUser.first_name || tgUser.last_name) {
        displayName = `${tgUser.first_name || ''} ${tgUser.last_name || ''}`.trim();
    } else {
        displayName = 'Пользователь';
    }

    if (usernameElement) {
        usernameElement.textContent = displayName;
    }
    if (profileUsernameElement) {
        profileUsernameElement.textContent = displayName;
    }

    // Обновляем аватар если есть
    const avatarElement = document.getElementById('user-avatar');
    if (avatarElement && tgUser.photo_url) {
        avatarElement.src = tgUser.photo_url;
        avatarElement.style.display = 'block';
        console.log('Avatar loaded:', tgUser.photo_url);
    }

    // Обновляем ID кошелька в профиле
    const walletIdElement = document.querySelector('.profile-item:nth-child(2) .profile-value');
    if (walletIdElement && state.userData) {
        walletIdElement.textContent = state.userData.wallet_id || 'CSH-00000000';
    }
}

// Простая функция пополнения баланса для демо
async function addDemoFunds() {
    if (!state.userData) {
        showAlert('Пользователь не найден');
        return;
    }

    try {
        showAlert('🔄 Пополнение баланса...');

        const amount = 100; // $100 для демо

        const response = await fetch(`${API_BASE}/user/simple-update-balance`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: state.userData.id,
                amount: amount
            })
        });

        const result = await response.json();

        if (result && result.success) {
            // Обновляем локальное состояние
            state.userBalance += amount;

            // Создаем транзакцию пополнения
            const depositTransaction = {
                type: "deposit",
                title: "Пополнение баланса",
                date: new Date().toLocaleDateString('ru-RU'),
                amount: amount,
                car_id: null
            };
            
            // Добавляем в начало всех списков
            state.recentActivities.unshift(depositTransaction);
            state.allTransactions.unshift(depositTransaction);

            // Обновляем интерфейс
            updateAllInterfaces();

            showAlert(`✅ Баланс пополнен на $${amount}! Текущий баланс: $${state.userBalance.toFixed(2)}`);
            
            // Перезагружаем данные с сервера для синхронизации
            setTimeout(() => {
                loadRealUserData();
            }, 500);
        } else {
            showAlert('❌ Ошибка при пополнении баланса');
        }

    } catch (error) {
        console.error('Error adding funds:', error);
        showAlert('❌ Ошибка при пополнении');
    }
}

async function updateUserBalance(userId, amount) {
    try {
        const response = await fetch(`${API_BASE}/user/update-balance`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: userId,
                amount: amount
            })
        });

        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Error updating balance:', error);
        return null;
    }
}

// ОБНОВЛЕННАЯ функция обновления всех интерфейсов
function updateAllInterfaces() {
    console.log('🔄 Updating all interfaces with fresh data...');

    // Обновляем балансы
    document.querySelectorAll('.balance-amount, .balance-amount-large').forEach(element => {
        element.textContent = `$${state.userBalance.toFixed(2)}`;
    });

    // Обновляем статистику флота
    const legendItems = document.querySelectorAll('.legend-item');
    if (legendItems.length >= 2) {
        legendItems[0].textContent = `Ваши авто (${state.userCars})`;
        legendItems[1].textContent = `Общий парк (${state.totalCars})`;
    }

    // Обновляем статистику дохода
    const statElements = document.querySelectorAll('.stat-value-small');
    if (statElements.length >= 2 && state.userStats) {
        statElements[0].textContent = `$${state.userStats.total_earnings?.toFixed(2) || '0.00'}`;
        const roi = state.userStats.total_investment > 0 ?
            ((state.userStats.total_earnings / state.userStats.total_investment) * 100).toFixed(1) : '0';
        statElements[1].textContent = `${roi}%`;
    }

    // Обновляем статистику флота
    const fleetStatCards = document.querySelectorAll('.fleet-stat-card');
    if (fleetStatCards.length >= 3 && state.userStats) {
        fleetStatCards[0].querySelector('.fleet-stat-value').textContent = state.userStats.total_cars || 0;
        fleetStatCards[1].querySelector('.fleet-stat-value').textContent = state.userStats.active_cars || 0;
        fleetStatCards[2].querySelector('.fleet-stat-value').textContent =
            (state.userStats.total_cars || 0) - (state.userStats.active_cars || 0);
    }

    // Обновляем списки
    updateMyCarsList();
    updateActivitiesList();

    // ВАЖНО: Принудительно обновляем каталог если мы на странице каталога
    if (state.currentPage === 'catalog') {
        forceUpdateCatalog();
    }

    // ВАЖНО: Обновляем детали автомобиля если мы на странице деталей
    if (state.currentPage === 'car-details' && state.currentCarId) {
        updateCarDetailsAfterPurchase(state.currentCarId);
    }

    // Перерисовываем график
    if (typeof initFleetChart === 'function') {
        initFleetChart();
    }

    console.log('✅ All interfaces updated with fresh data');
}

// Функция показа ошибки
function showErrorMessage(message) {
    showAlert(message);
}

async function loadUserStats() {
    try {
        if (!state.userData) return;

        console.log('Loading user stats...');
        const stats = await apiGetUserStats(state.userData.telegram_id);

        if (stats && !stats.error) {
            state.userStats = stats;
            // ОБНОВЛЯЕМ БАЛАНС из статистики
            if (stats.balance !== undefined) {
                state.userBalance = stats.balance;
            }
            state.userCars = stats.total_cars || 0;
            console.log('User stats loaded:', stats);
        }
    } catch (error) {
        console.error('Error loading user stats:', error);
    }
}

// Функция для сброса скролла на верх страницы
function resetScroll() {
    // Быстрый сброс без задержек
    const currentPage = document.querySelector('.page.active');
    if (currentPage) {
        currentPage.scrollTop = 0;
    }
    
    window.scrollTo(0, 0);
    document.body.scrollTop = 0;
    document.documentElement.scrollTop = 0;
}

// Функция загрузки автомобилей пользователя
async function loadUserCars() {
    try {
        if (!state.userData) return;

        console.log('🚗 Loading user cars...');
        const userCars = await apiGetUserCars(state.userData.telegram_id);

        if (userCars && Array.isArray(userCars)) {
            console.log('📊 Raw API response:', userCars);
            
            state.myCars = userCars;
            state.userCars = userCars.length;
            
            // ВАЖНО: Обновляем интерфейс
            updateMyCarsList();
            
            // ДЕБАГ
            console.log('✅ Авто загружены. Первый авто:', state.myCars[0]);
        }
    } catch (error) {
        console.error('❌ Error loading user cars:', error);
    }
}

// Функция загрузки транзакций пользователя
async function loadUserTransactions(loadMore = false) {
    try {
        if (!state.userData) return;

        console.log('🔄 Loading ALL user transactions...');

        // Если это первая загрузка, показываем скелетон или спиннер
        if (!loadMore && state.allTransactions.length === 0) {
            showTransactionsSkeleton();
        }

        const offset = loadMore ? state.allTransactionsOffset : 0;
        const response = await apiGetAllTransactions(state.userData.telegram_id, 10, offset);

        if (response && Array.isArray(response.transactions)) {
            if (loadMore) {
                // Добавляем к существующим транзакциям
                state.allTransactions = [...state.allTransactions, ...response.transactions];
                state.allTransactionsOffset += response.transactions.length;
            } else {
                // Загружаем первые 10 транзакций (ПЕРЕЗАПИСЫВАЕМ)
                state.allTransactions = response.transactions;
                state.allTransactionsOffset = response.transactions.length;
            }

            state.hasMoreAllTransactions = response.has_more;
            console.log('ALL transactions loaded:', state.allTransactions.length, 'Has more:', state.hasMoreAllTransactions);

            // НЕМЕДЛЕННО обновляем интерфейс
            updateActivitiesList();
        } else {
            // Если нет транзакций, показываем пустое состояние
            state.allTransactions = [];
            updateActivitiesList();
        }
    } catch (error) {
        console.error('Error loading transactions:', error);
        // При ошибке показываем пустое состояние
        state.allTransactions = [];
        updateActivitiesList();
    }
}

// Блокировка жестов масштабирования
document.addEventListener('gesturestart', function(e) {
    e.preventDefault();
});

document.addEventListener('gesturechange', function(e) {
    e.preventDefault();
});

document.addEventListener('gestureend', function(e) {
    e.preventDefault();
});

// Блокировка двойного тапа
let lastTouchEnd = 0;
document.addEventListener('touchend', function(event) {
    const now = (new Date()).getTime();
    if (now - lastTouchEnd <= 300) {
        event.preventDefault();
    }
    lastTouchEnd = now;
}, false);

// Блокировка двойного клика
document.addEventListener('dblclick', function(e) {
    e.preventDefault();
}, { passive: false });

function showTransactionsSkeleton() {
    const activityList = document.querySelector('.activity-list');
    if (!activityList) return;

    activityList.innerHTML = `
        <div class="activity-item-skeleton">
            <div class="skeleton-icon"></div>
            <div class="skeleton-details">
                <div class="skeleton-title"></div>
                <div class="skeleton-date"></div>
            </div>
            <div class="skeleton-amount"></div>
        </div>
        <div class="activity-item-skeleton">
            <div class="skeleton-icon"></div>
            <div class="skeleton-details">
                <div class="skeleton-title"></div>
                <div class="skeleton-date"></div>
            </div>
            <div class="skeleton-amount"></div>
        </div>
        <div class="activity-item-skeleton">
            <div class="skeleton-icon"></div>
            <div class="skeleton-details">
                <div class="skeleton-title"></div>
                <div class="skeleton-date"></div>
            </div>
            <div class="skeleton-amount"></div>
        </div>
    `;
}

async function updateWalletContent() {
    console.log('🔄 Updating wallet content...');

    // Обновляем баланс
    const balanceElement = document.querySelector('.balance-amount-large');
    if (balanceElement) {
        balanceElement.textContent = `$${state.userBalance.toFixed(2)}`;
    }

    // Обновляем обработчики для кнопок
    const depositBtn = document.querySelector('.wallet-btn.deposit');
    const withdrawBtn = document.querySelector('.wallet-btn.withdraw');
    
    if (depositBtn) {
        depositBtn.onclick = showCryptoModal;
        depositBtn.style.opacity = '1';
        depositBtn.style.cursor = 'pointer';
        depositBtn.disabled = false;
    }
    
    if (withdrawBtn) {
        withdrawBtn.onclick = withdrawFunds;
        withdrawBtn.style.opacity = '1';
        withdrawBtn.style.cursor = 'pointer';
        withdrawBtn.disabled = false;
    }

    // Обновляем кнопку получения прибыли
    updateClaimIncomeButton();

    console.log('✅ Wallet content updated');
}

async function updateWalletTransactions() {
    const activityList = document.querySelector('.activity-list');
    if (!activityList) return;

    // Загружаем финансовые транзакции (не используем state.recentActivities)
    const financialTransactions = await loadFinancialTransactions();

    if (financialTransactions.length === 0) {
        activityList.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #666;">
                <div style="font-size: 48px; margin-bottom: 16px;">💳</div>
                <div style="font-size: 16px; font-weight: 600;">У вас пока нет финансовых операций</div>
                <div style="font-size: 14px; margin-top: 8px;">Пополните баланс или выведите средства</div>
            </div>
        `;
        return;
    }

    // Используем state.financialTransactions вместо financialTransactions
    activityList.innerHTML = state.financialTransactions.map(transaction => {
        const icon = getTransactionIcon(transaction.type);
        const amountClass = transaction.amount > 0 ? 'positive' : 'negative';
        const amountSign = transaction.amount > 0 ? '+' : '';

        return `
        <div class="activity-item">
            <div class="activity-icon ${transaction.type}">${icon}</div>
            <div class="activity-details">
                <div class="activity-title">${transaction.title}</div>
                <div class="activity-date">${transaction.date}</div>
            </div>
            <div class="activity-amount ${amountClass}">
                ${amountSign}$${Math.abs(transaction.amount).toFixed(2)}
            </div>
        </div>
        `;
    }).join('');

    // Добавляем кнопку "Загрузить еще" если есть еще финансовые транзакции
    if (state.hasMoreFinancial) {
        const loadMoreBtn = document.createElement('button');
        loadMoreBtn.className = 'load-more-btn';
        loadMoreBtn.innerHTML = `
            <div style="text-align: center; padding: 16px; color: #CCC; cursor: pointer;">
                <div style="font-size: 14px; font-weight: 600;">Показать еще</div>
                <div style="font-size: 12px; margin-top: 4px;">Загрузить предыдущие операции</div>
            </div>
        `;
        loadMoreBtn.onclick = () => loadMoreFinancialTransactions();
        activityList.appendChild(loadMoreBtn);
    }
}

function getTransactionIcon(type) {
    const icons = {
        'deposit': '💳',
        'withdrawal': '🏦',
        'income': '💰',
        'purchase': '🚗', // Добавляем иконку для покупок
        'sale': '💰'
    };
    return icons[type] || '📊';
}

async function apiGetAllTransactions(telegramId, limit = 10, offset = 0) {
    try {
        const response = await fetch(`${API_BASE}/user/all-transactions?telegram_id=${telegramId}&limit=${limit}&offset=${offset}`);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Error getting all transactions:', error);
        return { transactions: [], has_more: false };
    }
}

async function loadMoreFinancialTransactions() {
    try {
        console.log('Loading more financial transactions...');
        await loadFinancialTransactions(true);
        updateWalletTransactions(); // Перерисовываем список
    } catch (error) {
        console.error('Error loading more financial transactions:', error);
        showAlert('Ошибка загрузки дополнительных операций');
    }
}

function resetPagination() {
    state.financialOffset = 0;
    state.allTransactionsOffset = 0;
    state.hasMoreFinancial = true;
    state.hasMoreAllTransactions = true;
    state.financialTransactions = [];
    state.allTransactions = []; // Очищаем и этот список
}

async function apiGetFinancialTransactions(telegramId, limit = 10, offset = 0) {
    try {
        const response = await fetch(`${API_BASE}/user/financial-transactions?telegram_id=${telegramId}&limit=${limit}&offset=${offset}`);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Error getting financial transactions:', error);
        return { transactions: [], has_more: false };
    }
}

// ДОЛЖНО БЫТЬ:
async function loadFinancialTransactions(loadMore = false) {
    try {
        if (!state.userData) return [];

        const offset = loadMore ? state.financialOffset : 0;
        const response = await apiGetFinancialTransactions(state.userData.telegram_id, 10, offset);

        if (response && Array.isArray(response.transactions)) {
            if (loadMore) {
                // Добавляем к существующим транзакциям
                state.financialTransactions = [...state.financialTransactions, ...response.transactions];
                state.financialOffset += response.transactions.length;
            } else {
                // Загружаем первые 10 транзакций (ПЕРЕЗАПИСЫВАЕМ, а не добавляем)
                state.financialTransactions = response.transactions;
                state.financialOffset = response.transactions.length;
            }

            state.hasMoreFinancial = response.has_more;
            console.log('Financial transactions loaded:', state.financialTransactions.length, 'Has more:', state.hasMoreFinancial);

            return state.financialTransactions;
        }
        return [];
    } catch (error) {
        console.error('Error loading financial transactions:', error);
        return [];
    }
}

// Улучшенная функция загрузки реальных данных
async function loadRealUserData() {
    try {
        console.log('🔄 Loading real user data...');

        if (state.userData) {
            // Получаем пользователя с сервера (с актуальным балансом)
            const userResponse = await fetch(`${API_BASE}/user?telegram_id=${state.userData.telegram_id}`);
            const userData = await userResponse.json();
            
            if (userData.user) {
                // ОБНОВЛЯЕМ БАЛАНС ИЗ СЕРВЕРА
                state.userBalance = userData.user.balance;
                state.userData = userData.user;
            }
            
            await loadUserStats();
            await loadUserCars();
            await loadUserTransactions();
            await checkAvailableIncome();
        }

        state.catalogCars = await apiGetCars();
        state.totalCars = 8;

        updateUI();
        updateCatalogContent();

    } catch (error) {
        console.error('Error loading real user data:', error);
        showAlert('Ошибка загрузки данных');
    }
}

async function apiCalculateSimpleIncome(userId) {
    try {
        const response = await fetch(`${API_BASE}/user/simple-income`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: userId
            })
        });

        const data = await response.json();
        console.log('💰 Simple income calculation result:', data);
        return data;
    } catch (error) {
        console.error('Error calculating simple income:', error);
        return null;
    }
}

// Добавьте эту функцию в script.js
function attachDirectPurchaseHandlers() {
    console.log('🔄 Attaching direct purchase handlers...');
    
    // Вешаем обработчики на ВСЕ кнопки покупки
    document.querySelectorAll('.buy-btn:not(.disabled)').forEach(btn => {
        // Удаляем старые обработчики
        const newBtn = btn.cloneNode(true);
        btn.parentNode.replaceChild(newBtn, btn);

        const carId = parseInt(newBtn.closest('.car-card').getAttribute('data-car-id'));

        newBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();

            console.log('🎯 DIRECT CLICK on buy button for car:', carId);
            handleDirectPurchase(carId);
        }, true);
    });
    
    console.log(`✅ Handlers attached to ${document.querySelectorAll('.buy-btn:not(.disabled)').length} buttons`);
}

// API функции
async function apiRequest(endpoint, options = {}) {
    try {
        const url = `${API_BASE}${endpoint}`;
        console.log('API Request:', url, options);

        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        });

        if (!response.ok) {
            const errorText = await response.text();
            console.error(`HTTP error! status: ${response.status}, response: ${errorText}`);
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API request error:', error);
        throw error;
    }
}

async function apiGetUser(telegramId) {
    try {
        const data = await apiRequest(`/user?telegram_id=${telegramId}`);
        return data.user;
    } catch (error) {
        console.error('Error getting user:', error);
        return null;
    }
}

async function apiCreateUser(telegramId, username, firstName, lastName) {
    try {
        // Проверяем есть ли сохраненный реферальный код
        const referralCode = localStorage.getItem('referral_code');
        console.log('📝 Создание пользователя с реферальным кодом:', referralCode);

        const data = await apiRequest('/user/create', {
            method: 'POST',
            body: JSON.stringify({
                telegram_id: telegramId,
                username: username,
                first_name: firstName,
                last_name: lastName,
                referral_code: referralCode || null
            })
        });

        // Удаляем код после использования
        if (referralCode) {
            localStorage.removeItem('referral_code');
        }

        return data.user;
    } catch (error) {
        console.error('Error creating user:', error);
        return null;
    }
}

async function apiGetCars(category = 'all') {
    try {
        const data = await apiRequest(`/cars?category=${category}`);
        console.log('📊 API cars data received:', data.cars); // ← ДЛЯ ОТЛАДКИ
        
        if (data.cars && Array.isArray(data.cars)) {
            // Проверяем, есть ли yield_rate в данных
            data.cars.forEach(car => {
                console.log(`🚗 ${car.name}: yield_rate=${car.yield_rate}, investment_days=${car.investment_days}`);
            });
        }
        
        return data.cars || [];
    } catch (error) {
        console.error('Error getting cars:', error);
        return [];
    }
}

async function apiGetCar(carId) {
    try {
        const data = await apiRequest(`/cars/${carId}`);
        return data.car;
    } catch (error) {
        console.error('Error getting car:', error);
        return null;
    }
}

// Новые API функции
async function apiGetUserStats(telegramId) {
    try {
        const data = await apiRequest(`/user/stats?telegram_id=${telegramId}`);
        return data;
    } catch (error) {
        console.error('Error getting user stats:', error);
        return {
            total_cars: 0,
            total_investment: 0,
            total_earnings: 0,
            active_cars: 0,
            balance: 0
        };
    }
}

async function apiGetUserTransactions(telegramId) {
    try {
        const data = await apiRequest(`/user/transactions?telegram_id=${telegramId}`);
        return data.transactions || [];
    } catch (error) {
        console.error('Error getting transactions:', error);
        return [];
    }
}

async function apiGetUserCars(telegramId) {
    try {
        const data = await apiRequest(`/user/cars?telegram_id=${telegramId}`);
        return data.cars || [];
    } catch (error) {
        console.error('Error getting user cars:', error);
        return [];
    }
}

// Обновленная API функция
async function apiPurchaseCar(userId, carId) {
    try {
        console.log('📤 Sending purchase request...');

        const response = await fetch(`${API_BASE}/cars/purchase`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: userId,
                car_id: carId
            })
        });

        const data = await response.json();
        console.log('📦 Response:', data);
        return data;

    } catch (error) {
        console.error('🌐 Network error:', error);
        return {
            success: false,
            error: 'Ошибка соединения'
        };
    }
}

function calculateDaysLeft(purchaseDate, investmentDays) {
    console.log(`📅 calculateDaysLeft:`, { 
        purchaseDate, 
        investmentDays,
        тип: typeof investmentDays 
    });
    
    // Если investmentDays undefined, null или 0
    if (!investmentDays || investmentDays === 0) {
        console.warn(`⚠️ investmentDays=${investmentDays}, использую 30`);
        investmentDays = 30;
    }
    
    // Преобразуем в число на всякий случай
    investmentDays = Number(investmentDays);
    
    if (!purchaseDate) {
        console.warn('⚠️ Нет purchaseDate');
        return `${investmentDays} дней`;
    }
    
    try {
        const purchase = new Date(purchaseDate);
        const now = new Date();
        
        if (isNaN(purchase.getTime())) {
            console.warn(`⚠️ Неверная дата: ${purchaseDate}`);
            return `${investmentDays} дней`;
        }
        
        // Разница в днях
        const diffMs = now - purchase;
        const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
        const daysLeft = investmentDays - diffDays;
        
        console.log(`   📊 Расчет: diffDays=${diffDays}, daysLeft=${daysLeft}`);
        
        if (daysLeft <= 0) {
            return 'Срок истек';
        } else if (daysLeft === 1) {
            return '1 день остался';
        } else if (daysLeft < 5) {
            return `${daysLeft} дня осталось`;
        } else {
            return `${daysLeft} дней осталось`;
        }
    } catch (error) {
        console.error('❌ Ошибка в calculateDaysLeft:', error);
        return `${investmentDays} дней`;
    }
}

// Добавьте эту функцию для полного сброса состояния карточки
function resetCarDetails() {
    const carDetailsPage = document.getElementById('car-details');
    if (carDetailsPage) {
        // Сбрасываем все содержимое к исходному состоянию
        carDetailsPage.querySelector('.car-detail-image').innerHTML = '';
        carDetailsPage.querySelector('.car-detail-info h2').textContent = 'Название автомобиля';
        carDetailsPage.querySelector('.car-status').textContent = 'Статус';
        carDetailsPage.querySelector('.car-status').className = 'car-status active';

        // Сбрасываем статистику
        carDetailsPage.querySelector('.stats-grid').innerHTML = `
            <div class="stat-item">
                <div class="stat-value">$0</div>
                <div class="stat-label">Стоимость доли</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">0</div>
                <div class="stat-label">Год выпуска</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">0%</div>
                <div class="stat-label">Доходность</div>
            </div>
        `;

        // Сбрасываем описание
        carDetailsPage.querySelector('.description-section').innerHTML = `
            <h3>Описание</h3>
            <p>Описание автомобиля</p>
            <div class="car-specs">
                <div class="spec-item">
                    <span class="spec-label">Пробег:</span>
                    <span class="spec-value">0 км</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Класс:</span>
                    <span class="spec-value">Класс</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Доступно долей:</span>
                    <span class="spec-value">0 из 0</span>
                </div>
            </div>
        `;

        // Сбрасываем кнопку
        const actionBtn = carDetailsPage.querySelector('.action-btn');
        actionBtn.textContent = 'Купить';
        actionBtn.className = 'action-btn buy';
        actionBtn.style.cssText = `
            background: #FFFFFF !important;
            color: #000000 !important;
            cursor: pointer !important;
            border: none !important;
            width: calc(100% - 32px) !important;
            margin: 0 16px 12px !important;
            padding: 12px 16px !important;
            border-radius: 12px !important;
            font-size: 14px !important;
            font-weight: 700 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.5px !important;
        `;
    }
}

// Функции навигации
function showPage(pageId) {
    console.log('Переход на страницу:', pageId);

    // БЫСТРОЕ ПЕРЕКЛЮЧЕНИЕ СРАЗУ СКРЫВАЕМ ТЕКУЩУЮ СТРАНИЦУ
    const currentActivePage = document.querySelector('.page.active');
    if (currentActivePage) {
        currentActivePage.classList.remove('active');
        // Немедленно скрываем визуально
        currentActivePage.style.display = 'none';
    }

    // Сбрасываем текущий автомобиль при переходе на ЛЮБУЮ страницу кроме car-details
    if (pageId !== 'car-details') {
        state.currentCarId = null;
        state.lastCarSource = null;
        console.log('🔄 Сброшены currentCarId и lastCarSource');
    }

    // Сбрасываем пагинацию при переходе на другую страницу
    if (pageId !== state.currentPage) {
        resetPagination();
    }

    // Показать выбранную страницу
    const targetPage = document.getElementById(pageId);
    if (targetPage) {
        // НЕМЕДЛЕННО показываем новую страницу
        targetPage.style.display = 'block';
        
        setTimeout(() => {
            targetPage.classList.add('active');
        }, 10);

        console.log('Страница показана:', pageId);
    } else {
        console.error('Страница не найдена:', pageId);
        return;
    }

    // Обновить навигацию
    document.querySelectorAll('.nav-item').forEach((navItem, index) => {
        const pages = ['dashboard', 'catalog', 'wallet', 'referrals', 'profile'];
        if (pages[index] === pageId) {
            navItem.classList.add('active');
        } else {
            navItem.classList.remove('active');
        }
    });

    // Обновить состояние
    state.currentPage = pageId;

    // СБРАСЫВАЕМ СКРОЛЛ
    resetScroll();

    setTimeout(() => {
        if (pageId === 'dashboard') {
            updateDashboardContent();
        } else if (pageId === 'catalog') {
            updateCatalogContent();
        } else if (pageId === 'wallet') {
            updateWalletContent();
        } else if (pageId === 'profile') {
            displayTelegramUserInfo();
        } else if (pageId === 'car-details' && state.currentCarId) {
            setupCarDetailsBuyButton(state.currentCarId);
        } else if (pageId === 'referrals') {
            updateReferralsContent();
        }
    }, 30);
}


function getCurrencyDisplaySymbol(currency) {
    const displayNames = {
        'usdt': 'USDT',
        'usdt_tron': 'USDT',
        'usdt_ton': 'USDT',
        'usdt_bep20': 'USDT',
        'ton': 'TON',
        'trx': 'TRX',
        'btc': 'BTC'
    };
    return displayNames.get(currency, currency.toUpperCase());
}

// Функция проверки доступности свайпа для конкретной страницы
function canSwipeBackForPage(pageId) {
    const pagesWithBack = ['car-details', 'catalog', 'wallet', 'profile'];
    return pagesWithBack.includes(pageId);
}

// Функция скрытия экрана загрузки и показа интерфейса
function hideLoadingScreen() {
    const loadingScreen = document.getElementById('loadingScreen');
    const app = document.getElementById('app');

    if (loadingScreen) {
        loadingScreen.style.display = 'none';
    }

    if (app) {
        app.style.display = 'block';
    }

    showPage('dashboard');
}

function switchTab(tabName) {
    console.log('Switching to tab:', tabName);

    // СБРАСЫВАЕМ СКРОЛЛ ПЕРЕД ПЕРЕКЛЮЧЕНИЕМ ВКЛАДОК
    resetScroll();

    state.activeTab = tabName;

    // Обновляем все табы
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });

    // Активируем выбранный таб
    event.target.classList.add('active');

    // Показываем соответствующий контент
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });

    const targetContent = document.getElementById(`${tabName}-content`);
    if (targetContent) {
        targetContent.classList.add('active');
    }

    // Обновляем контент если нужно
    if (tabName === 'fleet') {
        updateFleetContent();
    } else if (tabName === 'info') {
        updateDashboardContent();
    }

    // СБРАСЫВАЕМ СКРОЛЛ ПОСЛЕ ПЕРЕКЛЮЧЕНИЯ
    setTimeout(resetScroll, 50);
}

function filterCars(filter) {
    console.log('Filtering cars by:', filter);
    state.activeFilter = filter;

    // Обновляем активные кнопки фильтров
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    event.target.classList.add('active');

    updateCatalogContent();
}

function showCarDetails(carId, source = 'catalog') {
    console.log('🔄 showCarDetails called for car:', carId, 'source:', source);

    // СБРАСЫВАЕМ СКРОЛЛ ПЕРЕД ПОКАЗОМ ДЕТАЛЕЙ
    resetScroll();

    // ПРИНУДИТЕЛЬНО сбрасываем состояние карточки
    resetCarDetails();

    // Сбрасываем состояние
    state.currentCarId = carId;
    state.lastCarSource = source;

    console.log('Car details state set:', { currentCarId: state.currentCarId, lastCarSource: state.lastCarSource });

    // НЕМЕДЛЕННО скрываем текущую страницу
    const currentPage = document.querySelector('.page.active');
    if (currentPage) {
        currentPage.classList.remove('active');
        currentPage.style.display = 'none';
    }

    // Даем время на сброс DOM
    setTimeout(() => {
        // Поиск автомобиля в моем флоте
        const myCar = state.myCars.find(c => c.car_id === carId || c.id === carId);
        if (myCar && source === 'fleet') {
            console.log('🔍 DEBUG перед showMyCarDetails:');
            console.log('   myCar.investment_days:', myCar.investment_days);
            console.log('   Тип:', typeof myCar.investment_days);
            console.log('   Значение как число:', Number(myCar.investment_days));
            console.log('   Boolean:', Boolean(myCar.investment_days));
            console.log('   Проверка if (myCar.investment_days):', myCar.investment_days ? 'true' : 'false');
            console.log('   Проверка if (myCar.investment_days > 0):', myCar.investment_days > 0 ? 'true' : 'false');
            
            showMyCarDetails(myCar);
            return;
        }

        // Поиск в каталоге
        const catalogCar = state.catalogCars.find(c => c.id === carId);
        if (catalogCar) {
            console.log('✅ Found in catalog:', catalogCar.name);
            showCatalogCarDetails(catalogCar);
            return;
        }

        console.log('❌ Car not found:', carId);
        showAlert('Автомобиль не найден!');

        // Если автомобиль не найден, возвращаемся назад
        if (currentPage) {
            currentPage.style.display = 'block';
            currentPage.classList.add('active');
        }
    }, 16);
}

function getCarInvestmentDaysByDisplayName(carName) {
    if (!carName) return 30;
    
    const name = carName.toLowerCase();
    
    // 🔥 ЖЕСТКИЙ ХАРДКОД ДЛЯ ВСЕХ АВТОМОБИЛЕЙ
    if (name.includes('kia')) return 20;                // Kia Rio Comfort
    else if (name.includes('mazda')) return 25;         // Mazda 3 Hatchback
    else if (name.includes('audi')) return 25;          // Audi A6 Business
    else if (name.includes('toyota corolla') || name.includes('corolla')) return 30;  // Toyota Corolla Standard
    else if (name.includes('bmw')) return 40;           // BMW 3 Series Premium
    else if (name.includes('toyota camry') || name.includes('camry')) return 40;      // Toyota Camry Executive
    else if (name.includes('mercedes')) return 50;      // Mercedes-Benz S-Class
    else if (name.includes('porsche')) return 50;       // Porsche 911 Turbo S
    
    return 30; // fallback
}

function showMyCarDetails(car) {
    console.log('Showing my car details:', car);

    const carDetailsPage = document.getElementById('car-details');
    if (!carDetailsPage) return;

    carDetailsPage.style.display = 'block';
    setTimeout(() => {
        carDetailsPage.classList.add('active');
    }, 10);

    const catalogCar = state.catalogCars.find(c => c.id === car.car_id);
    const displayCar = catalogCar || car;

    if (!displayCar || !displayCar.name) {
        showAlert('Ошибка загрузки данных автомобиля');
        return;
    }

    // 🔥 ПРЯМОЙ ХАРДКОД ПО ИМЕНИ
    let investmentDays;
    const name = car.name.toLowerCase();
    
    if (name.includes('kia')) investmentDays = 20;
    else if (name.includes('mazda')) investmentDays = 25;
    else if (name.includes('audi')) investmentDays = 25;
    else if (name.includes('toyota corolla') || name.includes('corolla')) investmentDays = 30;
    else if (name.includes('bmw')) investmentDays = 40;
    else if (name.includes('toyota camry') || name.includes('camry')) investmentDays = 40;
    else if (name.includes('mercedes')) investmentDays = 50;
    else if (name.includes('porsche')) investmentDays = 50;
    else investmentDays = 30;
    
    console.log(`🎯 ХАРДКОД: ${car.name} = ${investmentDays} дней`);

    // Обновляем изображение
    const carImageElement = carDetailsPage.querySelector('.car-detail-image');
    const carImageUrl = getCarImage(displayCar);
    
    carImageElement.innerHTML = `
        <img src="${carImageUrl}" 
             alt="${displayCar.name}" 
             class="car-detail-img" 
             onerror="handleImageError(this, '${displayCar.name.replace(/'/g, "\\'")}')">
    `;

    // Обновляем название
    carDetailsPage.querySelector('.car-detail-info h2').textContent = displayCar.name;

    // Обновляем статус
    const statusElement = carDetailsPage.querySelector('.car-status');
    statusElement.textContent = car.is_active ? 'В сети' : 'На обслуживании';
    statusElement.className = `car-status ${car.is_active ? 'active' : 'maintenance'}`;

    // Рассчитываем дни
    const purchaseDate = new Date(car.purchase_date);
    const daysPassed = Math.floor((new Date() - purchaseDate) / (1000 * 60 * 60 * 24));
    const daysRemaining = Math.max(0, investmentDays - daysPassed);

    // Обновляем статистику
    const statsGrid = carDetailsPage.querySelector('.stats-grid');
    statsGrid.innerHTML = `
        <div class="stat-item">
            <div class="stat-value">$${car.purchase_price}</div>
            <div class="stat-label">Стоимость доли</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">${displayCar.yield_rate || 1}%</div>
            <div class="stat-label">Доходность в день</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">$${(car.total_earnings || 0).toFixed(2)}</div>
            <div class="stat-label">Общий доход</div>
        </div>
    `;

    // 🔥 ХАРДКОД В ОТОБРАЖЕНИИ
    const descriptionSection = carDetailsPage.querySelector('.description-section');
    if (descriptionSection) {
        descriptionSection.innerHTML = `
            <h3>Информация о владении</h3>
            <div class="car-specs">
                <div class="spec-item">
                    <span class="spec-label">Дата покупки:</span>
                    <span class="spec-value">${new Date(car.purchase_date).toLocaleDateString('ru-RU')}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Прошло дней:</span>
                    <span class="spec-value">${daysPassed} из ${investmentDays}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Осталось дней:</span>
                    <span class="spec-value">${daysRemaining}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Автоматическаяя продажа:</span>
                    <span class="spec-value" style="color: #00FF00; font-weight: bold;">
                        через ${daysRemaining} дней
                    </span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Количество долей:</span>
                    <span class="spec-value">${car.shares || 1}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Общий доход:</span>
                    <span class="spec-value" style="color: #00FF00;">+$${(car.total_earnings || 0).toFixed(2)}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Статус:</span>
                    <span class="spec-value ${car.is_active ? 'active-text' : 'maintenance-text'}">${car.is_active ? 'Активен' : 'Завершен'}</span>
                </div>
            </div>
            <div style="margin-top: 16px; padding: 12px; background: #1a1a1a; border-radius: 8px; border-left: 4px solid #00FF00;">
                <div style="color: #00FF00; font-weight: bold; font-size: 16px;">
                    🎯 Автоматическаяя продажа через ${daysRemaining} дней
                </div>
                <div style="color: #CCCCCC; font-size: 14px; margin-top: 4px;">
                    Через ${investmentDays} дней с момента покупки автомобиль будет автоматически продан 
                    и вы получите $${car.purchase_price} обратно на баланс
                </div>
            </div>
        `;
    }

    // Убираем кнопку продажи
    const actionBtn = carDetailsPage.querySelector('.action-btn');
    actionBtn.style.display = 'none';

    // Меняем заголовок
    carDetailsPage.querySelector('.page-header h2').textContent = 'Мой автомобиль';

    showPage('car-details');
}

function setupCarDetailsBuyButton(carId) {
    console.log('🎯 Setting up buy button for car details, carId:', carId);

    const actionBtn = document.querySelector('#car-details .action-btn');
    if (!actionBtn) {
        console.error('Action button not found');
        return;
    }

    // Используем единую функцию проверки владения
    const isOwned = isCarOwned(carId);

    console.log('Ownership result:', { carId, isOwned });

    // СОЗДАЕМ НОВУЮ КНОПКУ С НУЛЯ
    const newBtn = document.createElement('button');
    newBtn.className = 'action-btn';

    if (isOwned) {
        // Если автомобиль уже куплен
        newBtn.textContent = 'Приобретено';
        newBtn.classList.add('disabled');
        newBtn.style.cssText = `
            background: #666666 !important;
            color: #999999 !important;
            cursor: not-allowed !important;
            border: none !important;
            width: calc(100% - 32px) !important;
            margin: 0 16px 12px !important;
            padding: 12px 16px !important;
            border-radius: 12px !important;
            font-size: 14px !important;
            font-weight: 700 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.5px !important;
        `;
        newBtn.disabled = true;
    } else {
        // Если автомобиль доступен для покупки
        newBtn.textContent = 'Купить';
        newBtn.classList.add('buy');
        newBtn.style.cssText = `
            background: #FFFFFF !important;
            color: #000000 !important;
            cursor: pointer !important;
            border: none !important;
            width: calc(100% - 32px) !important;
            margin: 0 16px 12px !important;
            padding: 12px 16px !important;
            border-radius: 12px !important;
            font-size: 14px !important;
            font-weight: 700 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.5px !important;
        `;
        newBtn.disabled = false;

        // ДОБАВЛЯЕМ ПРОСТОЙ И НАДЕЖНЫЙ ОБРАБОТЧИК
        newBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();

            console.log('🎯 DETAILS BUY BUTTON CLICKED DIRECTLY, carId:', carId);

            // Блокируем кнопку сразу
            this.textContent = 'Покупка...';
            this.style.opacity = '0.6';
            this.style.cursor = 'not-allowed';
            this.disabled = true;

            // Вызываем покупку
            handleDirectPurchase(carId);
        }, true);
    }

    // ЗАМЕНЯЕМ СТАРУЮ КНОПКУ НА НОВУЮ
    const oldBtn = actionBtn;
    if (oldBtn.parentNode) {
        oldBtn.parentNode.replaceChild(newBtn, oldBtn);
    }

    console.log('✅ Buy button setup complete');
}

function showCatalogCarDetails(car) {
    console.log('Showing catalog car details:', car);
    
    const carDetailsPage = document.getElementById('car-details');
    if (!carDetailsPage) {
        console.error('Car details page not found');
        return;
    }

    // НЕМЕДЛЕННО показываем страницу деталей
    carDetailsPage.style.display = 'block';
    setTimeout(() => {
        carDetailsPage.classList.add('active');
    }, 10);

    // 🔥 ХАРДКОД: Получаем срок по имени автомобиля
    let investmentDays;
    const name = car.name.toLowerCase();
    
    if (name.includes('kia')) investmentDays = 20;
    else if (name.includes('mazda')) investmentDays = 25;
    else if (name.includes('audi')) investmentDays = 25;
    else if (name.includes('toyota corolla') || name.includes('corolla')) investmentDays = 30;
    else if (name.includes('bmw')) investmentDays = 40;
    else if (name.includes('toyota camry') || name.includes('camry')) investmentDays = 40;
    else if (name.includes('mercedes')) investmentDays = 50;
    else if (name.includes('porsche')) investmentDays = 50;
    else investmentDays = 30;
    
    console.log(`🎯 КАТАЛОГ ХАРДКОД: ${car.name} = ${investmentDays} дней`);

    // Обновляем изображение автомобиля
    const carImageElement = carDetailsPage.querySelector('.car-detail-image');
    const carImageUrl = getCarImage(car);
    console.log('Loading car image:', carImageUrl, 'for car:', car.name);

    carImageElement.innerHTML = `
        <img src="${carImageUrl}" 
             alt="${car.name}" 
             class="car-detail-img" 
             onerror="handleImageError(this, '${car.name.replace(/'/g, "\\'")}')">
    `;

    // Обновляем название автомобиля
    carDetailsPage.querySelector('.car-detail-info h2').textContent = car.name;

    // Обновляем статус
    const statusElement = carDetailsPage.querySelector('.car-status');
    statusElement.textContent = 'Доступно';
    statusElement.className = 'car-status active';

    // Обновляем статистику
    const statsGrid = carDetailsPage.querySelector('.stats-grid');
    statsGrid.innerHTML = `
        <div class="stat-item">
            <div class="stat-value">$${car.price}</div>
            <div class="stat-label">Стоимость доли</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">${car.year || '2023'}</div>
            <div class="stat-label">Год выпуска</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">${car.yield_rate || 1}%</div>
            <div class="stat-label">Доходность в день</div>
        </div>
    `;

    // 🔥 ХАРДКОД В ОТОБРАЖЕНИИ
    const descriptionSection = carDetailsPage.querySelector('.description-section');
    if (descriptionSection) {
        descriptionSection.innerHTML = `
            <h3>Описание</h3>
            <p>${car.description || 'Описание автомобиля'}</p>
            <div class="car-specs">
                <div class="spec-item">
                    <span class="spec-label">Пробег:</span>
                    <span class="spec-value">${car.mileage || '0 км'}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Класс:</span>
                    <span class="spec-value">${car.category === 'premium' ? 'Премиум' : 'Эконом'}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Доступно долей:</span>
                    <span class="spec-value">${car.available_shares || 0} из ${car.total_shares || 0}</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Срок инвестиции:</span>
                    <span class="spec-value" style="color: #00FF00; font-weight: bold;">${investmentDays} дней</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Автоматическаяя продажа:</span>
                    <span class="spec-value" style="color: #00FF00; font-weight: bold;">через ${investmentDays} дней</span>
                </div>
                <div class="spec-item">
                    <span class="spec-label">Доход за весь период:</span>
                    <span class="spec-value" style="color: #00FF00; font-weight: bold;">
                        +$${((car.price || 0) * (car.yield_rate || 1) / 100 * investmentDays).toFixed(2)}
                    </span>
                </div>
            </div>
            <div style="margin-top: 16px; padding: 12px; background: #1a1a1a; border-radius: 8px; border-left: 4px solid #00FF00;">
                <div style="color: #00FF00; font-weight: bold; font-size: 16px;">
                    🎯 Автоматическаяя продажа через ${investmentDays} дней
                </div>
                <div style="color: #CCCCCC; font-size: 14px; margin-top: 4px;">
                    После ${investmentDays} дней с момента покупки автомобиль будет автоматически продан 
                    и вы получите полную стоимость доли обратно на баланс
                </div>
            </div>
        `;
    }

    // Обновляем кнопку покупки
    const actionBtn = carDetailsPage.querySelector('.action-btn');
    actionBtn.textContent = 'Купить';
    actionBtn.className = 'action-btn buy';
    actionBtn.style.display = 'block';
    actionBtn.onclick = () => handleDirectPurchase(car.id);

    // Меняем заголовок страницы
    carDetailsPage.querySelector('.page-header h2').textContent = 'Детали автомобиля';

    showPage('car-details');
}

// ВЫЗЫВАЙТЕ ЭТУ ФУНКЦИЮ ПЕРИОДИЧЕСКИ
setInterval(checkAndFixCarDetailsButton, 1000);

// Функция для получения полного пути к изображению
function getCarImage(car) {
    if (!car || !car.image) {
        return 'images/car_placeholder.jpg';
    }

    // Если путь уже полный, возвращаем как есть
    if (car.image.includes('/')) {
        return car.image;
    }

    // Если путь начинается с images/, возвращаем как есть
    if (car.image.startsWith('images/')) {
        return car.image;
    }

    // Если это просто имя файла, добавляем images/
    return `images/${car.image}`;
}

// Инициализация круговой диаграммы
function initFleetChart() {
    const canvas = document.getElementById('fleetChart');
    if (!canvas) {
        console.log('Canvas element not found');
        return;
    }

    const ctx = canvas.getContext('2d');

    // Очищаем canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Рассчитываем проценты - УЛУЧШЕННАЯ ЛОГИКА
    const totalCars = state.totalCars || 1;
    const userCars = state.userCars || 0;
    const yourShare = (userCars / totalCars) * 100;

    console.log('Drawing chart:', { userCars, totalCars, yourShare });

    // Внешний круг (общий парк)
    ctx.beginPath();
    ctx.arc(50, 50, 40, 0, 2 * Math.PI);
    ctx.strokeStyle = '#666666';
    ctx.lineWidth = 8;
    ctx.stroke();

    // Доля пользователя
    if (yourShare > 0) {
        const userAngle = (yourShare / 100) * 2 * Math.PI;
        ctx.beginPath();
        ctx.arc(50, 50, 40, -0.5 * Math.PI, userAngle - 0.5 * Math.PI);
        ctx.strokeStyle = '#FFFFFF';
        ctx.lineWidth = 8;
        ctx.stroke();
    }

    // Обновляем текст в центре
    const centerText = document.querySelector('.chart-center');
    if (centerText) {
        centerText.textContent = `${Math.round(yourShare)}%`;
    }

    // Обновляем легенду
    const legendItems = document.querySelectorAll('.legend-item');
    if (legendItems.length >= 2) {
        legendItems[0].textContent = `Ваши авто (${userCars})`;
        legendItems[1].textContent = `Общий парк (${totalCars})`; // Теперь показывает 8 вместо 3
    }
}

// Обновление контента дашборда
function updateDashboardContent() {
    console.log('🔄 Updating dashboard content...');

    // Обновляем круговую диаграмму
    initFleetChart();

    // Обновляем статистику дохода
    const statElements = document.querySelectorAll('.stat-value-small');
    if (statElements.length >= 2 && state.userStats) {
        statElements[0].textContent = `$${state.userStats.total_earnings?.toFixed(2) || '0.00'}`;
        const roi = state.userStats.total_investment > 0 ?
            ((state.userStats.total_earnings / state.userStats.total_investment) * 100).toFixed(1) : '0';
        statElements[1].textContent = `${roi}%`;
    }

    // Обновляем легенду диаграммы
    const legendItems = document.querySelectorAll('.legend-item');
    if (legendItems.length >= 2) {
        legendItems[0].textContent = `Ваши авто (${state.userCars})`;
        legendItems[1].textContent = `Общий парк (${state.totalCars})`;
    }

    // ЗАГРУЖАЕМ транзакции для главной страницы
    console.log('🏠 Loading main page transactions...');
    loadUserTransactions(false); // false = не догружать, а загрузить заново

    console.log('✅ Dashboard content updated');
}

// Обновление контента "Мой флот"
function updateFleetContent() {
    // Обновляем статистику флота
    const statCards = document.querySelectorAll('.fleet-stat-card');
    if (statCards.length >= 3 && state.userStats) {
        statCards[0].querySelector('.fleet-stat-value').textContent = state.userStats.total_cars || 0;
        statCards[1].querySelector('.fleet-stat-value').textContent = state.userStats.active_cars || 0;
        statCards[2].querySelector('.fleet-stat-value').textContent =
            (state.userStats.total_cars || 0) - (state.userStats.active_cars || 0);
    }

    // Обновляем список автомобилей
    updateMyCarsList();
}

// Улучшенное обновление кошелька
function updateWalletContent() {
    console.log('Updating wallet content, balance:', state.userBalance);

    // Обновляем баланс в кошельке
    const balanceElement = document.querySelector('.balance-amount-large');
    if (balanceElement) {
        balanceElement.textContent = `$${state.userBalance.toFixed(2)}`;
        console.log('Wallet balance updated:', balanceElement.textContent);
    }

    // Обновляем историю операций
    updateActivitiesList();

    console.log('Wallet content updated');
}

function updateAllBalances() {
    console.log('Force updating all balances:', state.userBalance);

    // Обновляем все элементы баланса на всех страницах
    const balanceSelectors = [
        '.balance-amount',
        '.balance-amount-large',
        '.balance-amount-large-wallet'
    ];

    balanceSelectors.forEach(selector => {
        document.querySelectorAll(selector).forEach(element => {
            element.textContent = `$${state.userBalance.toFixed(2)}`;
        });
    });

    // Перерисовываем все графики
    initFleetChart();
}

// Обновление кошелька
function updateWalletContent() {
    console.log('Updating wallet content, balance:', state.userBalance);
    
    // Обновляем баланс
    const balanceElement = document.querySelector('.balance-amount-large');
    if (balanceElement) {
        balanceElement.textContent = `$${state.userBalance.toFixed(2)}`;
    }
    
    // Обновляем обработчики для кнопок - ВАЖНО: убираем блокировку кнопки вывода
    const depositBtn = document.querySelector('.wallet-btn.deposit');
    const withdrawBtn = document.querySelector('.wallet-btn.withdraw');
    
    if (depositBtn) {
        depositBtn.onclick = showCryptoModal;
        depositBtn.style.opacity = '1';
        depositBtn.style.cursor = 'pointer';
        depositBtn.disabled = false;
    }
    
    if (withdrawBtn) {
        withdrawBtn.onclick = withdrawFunds;
        withdrawBtn.style.opacity = '1';
        withdrawBtn.style.cursor = 'pointer';
        withdrawBtn.disabled = false;
        
        // Убираем проверку баланса - кнопка всегда активна
        // Пользователь сам увидит сообщение если баланс 0
    }
    
    // Обновляем историю операций
    updateActivitiesList();
}

// Обновление списка автомобилей пользователя
function updateMyCarsList() {
    const carList = document.querySelector('.car-list');
    if (!carList) return;

    if (state.myCars.length === 0) {
        carList.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #666;">
                <div style="font-size: 48px; margin-bottom: 16px;">🚗</div>
                <div style="font-size: 16px; font-weight: 600;">У вас пока нет автомобилей</div>
                <div style="font-size: 14px; margin-top: 8px;">Купите первый автомобиль в каталоге</div>
            </div>
        `;
        return;
    }

    carList.innerHTML = state.myCars.map(car => {
        const dailyIncome = (car.purchase_price * 0.01).toFixed(2);
        
        // 🔥 ПРЯМОЙ ХАРДКОД ПО ИМЕНИ
        let investmentDays;
        const name = car.name.toLowerCase();
        
        if (name.includes('kia')) investmentDays = 20;
        else if (name.includes('mazda')) investmentDays = 25;
        else if (name.includes('audi')) investmentDays = 25;
        else if (name.includes('toyota corolla') || name.includes('corolla')) investmentDays = 30;
        else if (name.includes('bmw')) investmentDays = 40;
        else if (name.includes('toyota camry') || name.includes('camry')) investmentDays = 40;
        else if (name.includes('mercedes')) investmentDays = 50;
        else if (name.includes('porsche')) investmentDays = 50;
        else investmentDays = 30;
        
        const daysLeft = calculateDaysLeft(car.purchase_date, investmentDays);
        const daysLeftClass = daysLeft.includes('истек') ? 'expired' : 
                             (daysLeft.includes('1') ? 'warning' : 'normal');

        return `
        <div class="my-car-item" onclick="showMyCarDetails(${JSON.stringify(car).replace(/"/g, '&quot;')})">
            <div class="car-icon">
                <img src="${getCarImage(car)}" alt="${car.name}" class="car-icon-img" 
                     onerror="handleImageError(this, '${car.name}')">
            </div>
            <div class="car-details">
                <div class="car-name">${car.name}</div>
                <div class="car-info">
                    <span class="car-income">+$${dailyIncome}/день</span>
                    <div class="car-extra-info">
                        <span class="car-status ${car.is_active ? 'active' : 'maintenance'}">
                            ${car.is_active ? 'В сети' : 'Обслуживание'}
                        </span>
                        <span class="car-days-left ${daysLeftClass}">
                            ${daysLeft}
                        </span>
                    </div>
                </div>
            </div>
            <div class="car-arrow">›</div>
        </div>
        `;
    }).join('');
}

// Обновление списка операций
function updateActivitiesList() {
    const activityList = document.querySelector('.activity-list');
    if (!activityList) return;

    // Если мы не на главной странице, не обновляем список операций
    if (state.currentPage !== 'dashboard') {
        return;
    }

    console.log('🔄 Updating activities list for MAIN PAGE');
    console.log('All transactions count:', state.allTransactions.length);

    let transactionsToShow = state.allTransactions;
    let isEmpty = transactionsToShow.length === 0;

    if (isEmpty) {
        activityList.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #666;">
                <div style="font-size: 48px; margin-bottom: 16px;">📊</div>
                <div style="font-size: 16px; font-weight: 600;">У вас пока нет операций</div>
                <div style="font-size: 14px; margin-top: 8px;">Совершите первую покупку в каталоге</div>
            </div>
        `;
        return;
    }

    // Рендерим ВСЕ транзакции на главной странице
    activityList.innerHTML = transactionsToShow.map(activity => {
        const icon = getTransactionIcon(activity.type);
        const amountClass = activity.amount > 0 ? 'positive' : 'negative';
        const amountSign = activity.amount > 0 ? '+' : '';

        return `
        <div class="activity-item">
            <div class="activity-icon ${activity.type}">${icon}</div>
            <div class="activity-details">
                <div class="activity-title">${activity.title}</div>
                <div class="activity-date">${activity.date}</div>
            </div>
            <div class="activity-amount ${amountClass}">
                ${amountSign}$${Math.abs(activity.amount).toFixed(2)}
            </div>
        </div>
        `;
    }).join('');

    // Добавляем кнопку "Загрузить еще" если есть еще транзакции
    if (state.hasMoreAllTransactions) {
        const loadMoreBtn = document.createElement('button');
        loadMoreBtn.className = 'load-more-btn';
        loadMoreBtn.innerHTML = `
            <div style="text-align: center; padding: 16px; color: #CCC; cursor: pointer;">
                <div style="font-size: 14px; font-weight: 600;">Показать еще</div>
                <div style="font-size: 12px; margin-top: 4px;">Загрузить предыдущие операции</div>
            </div>
        `;
        loadMoreBtn.onclick = () => {
            console.log('Loading more transactions...');
            loadMoreTransactions();
        };
        activityList.appendChild(loadMoreBtn);
    }
}

async function loadMoreTransactions() {
    try {
        console.log('Loading more transactions...');
        await loadUserTransactions(true);
    } catch (error) {
        console.error('Error loading more transactions:', error);
        showAlert('Ошибка загрузки дополнительных операций');
    }
}

// Обновление каталога
function updateCatalogContent() {
    const carsGrid = document.querySelector('.cars-grid');
    if (!carsGrid) return;

    let cars = state.catalogCars;
    if (state.activeFilter !== 'all') {
        cars = cars.filter(car => car.category === state.activeFilter);
    }

    carsGrid.innerHTML = cars.map(car => {
        const [brand, ...modelParts] = car.name.split(' ');
        const model = modelParts.join(' ');

        // Используем единую функцию проверки владения
        const isOwned = isCarOwned(car.id);

        return `
        <div class="car-card" data-car-id="${car.id}">
            <div class="car-image-section" onclick="showCarDetails(${car.id}, 'catalog')">
                <img src="${getCarImage(car)}" alt="${car.name}" class="car-image" 
                     onerror="handleImageError(this, '${car.name}')">
                <div class="car-badge ${car.category}">
                    ${car.category === 'economy' ? 'Эконом' : 'Премиум'}
                </div>
            </div>
            <div class="car-info-section" onclick="showCarDetails(${car.id}, 'catalog')">
                <div class="car-main-info">
                    <div class="car-year-mileage">
                        <span class="car-year">${car.year}</span>
                        <span class="car-mileage">${car.mileage}</span>
                    </div>
                    <div class="car-brand-model">
                        <h3 class="car-brand">${brand}</h3>
                        <h2 class="car-model">${model}</h2>
                    </div>
                    <!-- ДОБАВЛЕНО ОПИСАНИЕ -->
                    <div class="car-description">
                        ${car.description || 'Надежный автомобиль для каршеринга'}
                    </div>
                </div>
                <div class="car-price-section">
                    <div class="car-price">$${car.price}</div>
                    <div class="car-price-label">/ доля</div>
                    <div class="car-yield">${car.yield_rate || 1}% в день</div>
                </div>
            </div>
            <button class="buy-btn ${isOwned ? 'disabled' : ''}" 
                    ${isOwned ? 'disabled' : ''}
                    style="${isOwned ? 'background: #666666; color: #999999; cursor: not-allowed;' : ''}">
                ${isOwned ? 'Приобретено' : 'Купить'}
            </button>
        </div>
        `;
    }).join('');

    // ВЕШАЕМ ОБРАБОТЧИКИ сразу после рендера
    setTimeout(() => {
        attachDirectPurchaseHandlers();
    }, 100);
}

// Исправленная функция updateCarDetailsAfterPurchase
function updateCarDetailsAfterPurchase(carId) {
    console.log('🔄 Updating car details after purchase for car:', carId);

    if (state.currentPage !== 'car-details' || state.currentCarId !== carId) {
        console.log('Not on car details page or different car');
        return;
    }

    // ПРОСТО ОБНОВЛЯЕМ КНОПКУ
    setupCarDetailsBuyButton(carId);

    console.log('✅ Car details button updated');
}

// Прямая функция покупки
async function handleDirectPurchase(carId) {
    console.log('🛒 STARTING PURCHASE FOR CAR:', carId);

    // Используем единую функцию проверки владения
    if (isCarOwned(carId)) {
        console.log('❌ Car already owned');
        showAlert('❌ Вы уже владеете этим автомобилем!');

        // Обновляем кнопку в деталях
        if (state.currentPage === 'car-details' && state.currentCarId === carId) {
            setupCarDetailsBuyButton(carId);
        }
        return;
    }

    if (purchaseInProgress) {
        showAlert('⏳ Покупка уже обрабатывается...');
        return;
    }

    purchaseInProgress = true;

    // Ссылка на кнопку в деталях
    let detailsBtn = null;
    if (state.currentPage === 'car-details') {
        detailsBtn = document.querySelector('#car-details .action-btn');
    }

    try {
        // Блокируем кнопку независимо от страницы
        const buttonsToBlock = [];
        
        if (state.currentPage === 'car-details') {
            const detailsBtn = document.querySelector('#car-details .action-btn');
            if (detailsBtn) buttonsToBlock.push(detailsBtn);
        }
        
        // Блокируем кнопку в каталоге
        const catalogBtn = document.querySelector(`.car-card[data-car-id="${carId}"] .buy-btn`);
        if (catalogBtn) buttonsToBlock.push(catalogBtn);

        buttonsToBlock.forEach(btn => {
            if (btn && !btn.classList.contains('disabled')) {
                btn.textContent = 'Покупка...';
                btn.style.opacity = '0.6';
                btn.style.cursor = 'not-allowed';
                btn.disabled = true;
            }
        });

        // Быстрые проверки
        if (!state.userData) {
            showAlert('❌ Пользователь не найден');
            return;
        }

        const car = state.catalogCars.find(c => c.id === carId);
        if (!car) {
            showAlert('❌ Автомобиль не найден');
            return;
        }

        // Проверка владения
        const alreadyOwned = state.myCars.find(c => c.car_id === carId && c.is_active);
        if (alreadyOwned) {
            showAlert('❌ Вы уже владеете этим автомобилем!');
            return;
        }

        // Проверка баланса
        if (state.userBalance < car.price) {
            showAlert(`❌ Недостаточно средств! Нужно: $${car.price}`);
            return;
        }

        // ПРОСТОЙ ЗАПРОС К API
        const result = await apiPurchaseCar(state.userData.id, car.id);

        if (result && result.success) {
            // УСПЕШНАЯ ПОКУПКА - СРАЗУ ОБНОВЛЯЕМ ИНТЕРФЕЙС
            state.userBalance -= car.price;

            // ВАЖНО: Обновляем кнопку в деталях автомобиля
            if (state.currentPage === 'car-details' && state.currentCarId === carId) {
                console.log('🔄 Updating details button after purchase');
                setupCarDetailsBuyButton(carId);
            }

            // Добавляем автомобиль в состояние
            const newCar = {
                id: Date.now(),
                user_id: state.userData.id,
                car_id: car.id,
                shares: 1,
                purchase_price: car.price,
                purchase_date: new Date().toISOString(),
                total_earnings: 0,
                is_active: true,
                name: car.name,
                image: car.image
            };
            state.myCars.push(newCar);

            // ВАЖНО: НЕМЕДЛЕННО обновляем ВСЕ интерфейсы
            updateAllInterfaces();

            // ОСОБЕННО ВАЖНО: перерисовываем каталог полностью
            updateCatalogContent();

            showAlert(`✅ Успешно! ${car.name} куплен за $${car.price}`);

            // Перезагружаем данные с сервера в фоне для синхронизации
            setTimeout(() => {
                loadRealUserData();
            }, 1000);

        } else {
            const errorMsg = result?.error || 'Ошибка сервера';
            showAlert(`❌ Ошибка покупки: ${errorMsg}`);

            // Разблокируем кнопки при ошибке
            buttonsToBlock.forEach(btn => {
                if (btn) {
                    btn.textContent = 'Купить';
                    btn.style.opacity = '1';
                    btn.style.cursor = 'pointer';
                    btn.disabled = false;
                }
            });
        }

    } catch (error) {
        console.error('💥 Purchase error:', error);
        showAlert('❌ Ошибка сети при покупке');

        // Разблокируем все кнопки при ошибке
        const catalogBtn = document.querySelector(`.car-card[data-car-id="${carId}"] .buy-btn`);
        if (catalogBtn) {
            catalogBtn.textContent = 'Купить';
            catalogBtn.style.opacity = '1';
            catalogBtn.style.cursor = 'pointer';
            catalogBtn.disabled = false;
        }
        
        if (state.currentPage === 'car-details') {
            const detailsBtn = document.querySelector('#car-details .action-btn');
            if (detailsBtn) {
                detailsBtn.textContent = 'Купить';
                detailsBtn.style.opacity = '1';
                detailsBtn.style.cursor = 'pointer';
                detailsBtn.disabled = false;
            }
        }
    } finally {
        purchaseInProgress = false;
    }
}

// Функция для полного обновления каталога
function forceUpdateCatalog() {
    console.log('🔄 Force updating catalog...');
    
    // Полностью перерисовываем каталог
    updateCatalogContent();
    
    // Обновляем кнопку в деталях если открыта страница деталей
    if (state.currentCarId && document.getElementById('car-details').classList.contains('active')) {
        updatePurchaseButton(state.currentCarId);
    }
    
    // Принудительно обновляем все кнопки покупки в каталоге
    setTimeout(() => {
        document.querySelectorAll('.car-card').forEach(card => {
            const carId = parseInt(card.getAttribute('data-car-id'));
            updatePurchaseButton(carId);
        });
    }, 100);
}

// Функция для мгновенного обновления кнопки покупки
function updatePurchaseButton(carId) {
    // Обновляем кнопку в каталоге
    const catalogBtn = document.querySelector(`.car-card[data-car-id="${carId}"] .buy-btn`);
    if (catalogBtn) {
        // Используем единую функцию проверки владения
        const isOwned = isCarOwned(carId);

        if (isOwned) {
            catalogBtn.textContent = 'Приобретено';
            catalogBtn.classList.add('disabled');
            catalogBtn.disabled = true;
            catalogBtn.style.background = '#666666';
            catalogBtn.style.color = '#999999';
            catalogBtn.style.cursor = 'not-allowed';
        } else {
            catalogBtn.textContent = 'Купить';
            catalogBtn.classList.remove('disabled');
            catalogBtn.disabled = false;
            catalogBtn.style.background = '#FFFFFF';
            catalogBtn.style.color = '#000000';
            catalogBtn.style.cursor = 'pointer';
        }
    }

    // Обновляем кнопку в деталях автомобиля если открыта страница этого автомобиля
    if (state.currentCarId === carId && document.getElementById('car-details').classList.contains('active')) {
        const detailsBtn = document.querySelector('#car-details .action-btn');
        if (detailsBtn) {
            // Используем единую функцию проверки владения
            const isOwned = isCarOwned(carId);

            if (isOwned) {
                detailsBtn.textContent = 'Приобретено';
                detailsBtn.className = 'action-btn disabled';
                detailsBtn.onclick = null;
                detailsBtn.style.cssText = `
                    background: #666666 !important;
                    color: #999999 !important;
                    cursor: not-allowed !important;
                    border: none !important;
                    width: calc(100% - 32px) !important;
                    margin: 0 16px 12px !important;
                    padding: 12px 16px !important;
                    border-radius: 12px !important;
                    font-size: 14px !important;
                    font-weight: 700 !important;
                    text-transform: uppercase !important;
                    letter-spacing: 0.5px !important;
                `;
            } else {
                detailsBtn.textContent = 'Купить';
                detailsBtn.className = 'action-btn buy';
                detailsBtn.onclick = function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    handleDirectPurchase(carId);
                };
                detailsBtn.style.cssText = `
                    background: #FFFFFF !important;
                    color: #000000 !important;
                    cursor: pointer !important;
                    border: none !important;
                    width: calc(100% - 32px) !important;
                    margin: 0 16px 12px !important;
                    padding: 12px 16px !important;
                    border-radius: 12px !important;
                    font-size: 14px !important;
                    font-weight: 700 !important;
                    text-transform: uppercase !important;
                    letter-spacing: 0.5px !important;
                `;
            }
        }
    }
}

async function completeDirectPurchase(car) {
    console.log('✅ Completing purchase for:', car.name);

    try {
        // 1. НЕМЕДЛЕННО обновляем интерфейс без ожидания сервера
        state.userBalance -= car.price;

        // 2. Добавляем автомобиль в состояние
        const newCar = {
            id: Date.now(),
            user_id: state.userData.id,
            car_id: car.id,
            shares: 1,
            purchase_price: car.price,
            purchase_date: new Date().toISOString(),
            total_earnings: 0,
            is_active: true,
            name: car.name,
            image: car.image
        };

        state.myCars.push(newCar);
        state.userCars = state.myCars.length;

        // 3. ПРИНУДИТЕЛЬНО перезагружаем транзакции с сервера
        await loadUserTransactions(false); // false = полная перезагрузка


        // 3. Добавляем транзакцию
        state.recentActivities.unshift({
            type: "purchase",
            title: `Покупка ${car.name}`,
            date: new Date().toLocaleDateString('ru-RU'),
            amount: -car.price,
            car_id: car.id
        });

        // 4. НЕМЕДЛЕННО обновляем интерфейс
        updateAllInterfaces();

        // 5. Показываем успех
        showAlert(`✅ Успешно! ${car.name} куплен.\n\n📈 Ежедневный доход: $${(car.price * 0.01).toFixed(2)}\n⏰ Срок инвестиции: 30 дней\n💰 Возврат: $${car.price} через 30 дней`);

        // 6. Переходим на главную
        setTimeout(() => {
            showPage('dashboard');
            // Перезагружаем данные с сервера в фоне
            loadRealUserData().catch(console.error);
        }, 2000);

    } catch (error) {
        console.error('💥 Complete purchase error:', error);
        showAlert('❌ Ошибка при завершении покупки');
    }
}

// Добавьте эту функцию для криптопополнения
async function showCryptoDeposit() {
    if (isModalOpen) return;
    isModalOpen = true;

    try {
        const modal = createModal('Криптопополнение');

        // Загружаем список валют
        const currenciesResponse = await fetch(`${API_BASE}/crypto/currencies`);
        const currenciesData = await currenciesResponse.json();

        const content = document.createElement('div');
        content.innerHTML = `
            <div style="margin-bottom: 20px;">
                <div style="color: #CCC; margin-bottom: 8px;">Сумма ($)</div>
                <input type="number" id="cryptoAmount" 
                       value="50" min="10" max="1000"
                       style="width: 100%; padding: 16px; background: #2A2A2A; 
                              border: 1px solid #444; border-radius: 12px; 
                              color: white; font-size: 16px;">
            </div>
            
            <div style="margin-bottom: 20px;">
                <div style="color: #CCC; margin-bottom: 8px;">Криптовалюта</div>
                <select id="cryptoCurrency" style="width: 100%; padding: 16px; 
                       background: #2A2A2A; border: 1px solid #444; 
                       border-radius: 12px; color: white; font-size: 16px;">
                    ${currenciesData.currencies.map(currency => 
                        `<option value="${currency.code}">${currency.name}</option>`
                    ).join('')}
                </select>
            </div>
            
            <button id="createCryptoPayment" style="width: 100%; padding: 18px; 
                   background: #FFFFFF; border: none; border-radius: 12px; 
                   color: #000000; font-weight: 700; font-size: 16px; 
                   cursor: pointer; margin-bottom: 12px;">
                Создать платеж
            </button>
            
            <button class="close-btn" style="width: 100%; padding: 12px; 
                   background: transparent; border: 1px solid #666; 
                   border-radius: 12px; color: #CCC;">
                Отмена
            </button>
        `;

        content.querySelector('#createCryptoPayment').addEventListener('click', async () => {
            const amount = parseFloat(content.querySelector('#cryptoAmount').value);
            const currency = content.querySelector('#cryptoCurrency').value;

            await createCryptoPayment(amount, currency);
        });

        content.querySelector('.close-btn').addEventListener('click', () => {
            closeModal();
        });

        modal.querySelector('.modal-content').appendChild(content);
        document.body.appendChild(modal);
        currentModal = modal;

    } catch (error) {
        console.error('Error showing crypto deposit:', error);
        showAlert('Ошибка загрузки криптовалют');
        isModalOpen = false;
    }
}

// Обновите функцию loadRealUserData чтобы она вызывала начисление дохода
async function loadRealUserData() {
    try {
        console.log('🔄 Loading real user data...');

        if (state.userData) {
            await loadUserStats();
            await loadUserCars();
            await loadUserTransactions(); // Загружает ВСЕ транзакции для главной
            await checkAvailableIncome();
        }

        state.catalogCars = await apiGetCars();
        state.totalCars = 8; // Фиксируем общее количество

        updateUI();
        updateCatalogContent();

    } catch (error) {
        console.error('Error loading real user data:', error);
        showAlert('Ошибка загрузки данных');
    }
}

// Добавьте API функцию для начисления дохода
async function apiCalculateDailyIncome(userId) {
    try {
        const response = await fetch(`${API_BASE}/user/calculate-income`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: userId
            })
        });

        const data = await response.json();
        console.log('💰 Daily income calculation result:', data);
        return data;
    } catch (error) {
        console.error('Error calculating daily income:', error);
        return null;
    }
}

function initializeIsolatedPurchaseSystem() {
    // Вешаем обработчики НАПРЯМУЮ на кнопки при каждом обновлении каталога
    // Это будет вызвано после updateCatalogContent()
}

// Новая улучшенная функция handlePurchase
async function handlePurchase(carId, event) {
    if (event) {
        event.stopPropagation();
        event.preventDefault();
    }

    console.log('🚗 Handle purchase called for car:', carId);

    if (!state.userData) {
        showAlert('❌ Пользователь не найден');
        return;
    }

    const car = state.catalogCars.find(c => c.id === carId);
    if (!car) {
        showAlert('❌ Автомобиль не найден!');
        return;
    }

    // Проверяем, не куплен ли уже автомобиль
    const alreadyOwned = state.myCars.find(c => c.car_id === carId && c.is_active);
    if (alreadyOwned) {
        showAlert('❌ Вы уже владеете этим автомобилем!');
        return;
    }

    if (state.userBalance < car.price) {
        showAlert('❌ Недостаточно средств на балансе!');
        showPage('wallet');
        return;
    }

    // Показываем подтверждение
    const confirmMessage = `Вы уверены, что хотите купить долю в ${car.name} за $${car.price}?\n\n📈 Доходность: 1% в день\n⏰ Срок инвестиции: 30 дней\n💰 Возврат инвестиций: через 30 дней`;

    if (window.Telegram?.WebApp?.showConfirm) {
        tg.showConfirm(confirmMessage, (result) => {
            if (result === 'yes') {
                processCarPurchase(car);
            }
        });
    } else {
        if (confirm(confirmMessage)) {
            processCarPurchase(car);
        }
    }
}

// Новая функция процесса покупки
async function processCarPurchase(car) {
    try {
        console.log('🔄 Starting purchase process for:', car.name);

        showAlert('🔄 Обработка покупки...');

        const result = await apiPurchaseCar(state.userData.id, car.id);
        console.log('📨 Purchase API result:', result);

        if (result && result.success) {
            // Успешная покупка - обновляем состояние
            await handleSuccessfulPurchase(car);
        } else {
            showAlert(`❌ ${result.error || 'Ошибка при покупке'}`);
        }

    } catch (error) {
        console.error('💥 Purchase process error:', error);
        showAlert('❌ Ошибка сети при покупке');
    }
}

// Функция для обработки успешной покупки
async function handleSuccessfulPurchase(car) {
    // Обновляем баланс
    state.userBalance -= car.price;

    // Создаем объект нового автомобиля
    const newCar = {
        id: Date.now(), // временный ID
        user_id: state.userData.id,
        car_id: car.id,
        shares: 1,
        purchase_price: car.price,
        purchase_date: new Date().toISOString(),
        total_earnings: 0,
        is_active: true,
        name: car.name,
        image: car.image,
        yield: car.yield_rate || 30.0
    };

    // Добавляем в мой флот
    state.myCars.push(newCar);
    state.userCars = state.myCars.length;

    // Добавляем транзакцию
    state.recentActivities.unshift({
        type: "purchase",
        title: `Покупка ${car.name}`,
        date: new Date().toLocaleDateString('ru-RU'),
        amount: -car.price,
        car_id: car.id
    });

    // Обновляем статистику
    if (state.userStats) {
        state.userStats.total_cars = state.myCars.length;
        state.userStats.total_investment += car.price;
        state.userStats.active_cars = state.myCars.filter(c => c.is_active).length;
        state.userStats.balance = state.userBalance;
    }

    // Показываем успех
    showAlert(`✅ Покупка успешна! ${car.name} добавлен в ваш флот.`);

    // Обновляем интерфейс
    updateUI();
    updateCatalogContent();

    // Переходим на главную через секунду
    setTimeout(() => {
        showPage('dashboard');
    }, 1000);
}

// НОВАЯ: Универсальная функция для покупки
function setupPurchaseHandlers() {
    console.log('🔄 Setting up purchase handlers...');

    // Делегирование событий для всех кнопок покупки
    document.addEventListener('click', function(event) {
        const target = event.target;

        // Обработка кнопок в каталоге
        if (target.classList.contains('buy-btn') && !target.classList.contains('disabled')) {
            event.preventDefault();
            event.stopPropagation();

            const carId = target.getAttribute('data-car-id');
            if (carId) {
                console.log('🎯 Buy button clicked for car:', carId);
                handlePurchase(parseInt(carId));
            }
            return;
        }

        // Обработка кнопки в деталях автомобиля
        if (target.classList.contains('action-btn') && target.classList.contains('buy')) {
            event.preventDefault();
            event.stopPropagation();

            if (state.currentCarId) {
                console.log('🎯 Buy button in details clicked for car:', state.currentCarId);
                handlePurchase(state.currentCarId);
            }
            return;
        }
    });
}

// НОВАЯ: Упрощенная функция покупки
async function handlePurchase(carId) {
    console.log('🚗 Starting purchase for car:', carId);

    if (!state.userData) {
        showAlert('❌ Пользователь не найден');
        return;
    }

    const car = state.catalogCars.find(c => c.id === carId);
    if (!car) {
        showAlert('❌ Автомобиль не найден!');
        return;
    }

    // Проверяем, не куплен ли уже автомобиль
    const alreadyOwned = state.myCars.find(c => c.car_id === carId && c.is_active);
    if (alreadyOwned) {
        showAlert('❌ Вы уже владеете этим автомобилем!');
        updateCatalogContent(); // Обновляем интерфейс
        return;
    }

    if (state.userBalance < car.price) {
        showAlert('❌ Недостаточно средств на балансе!');
        showPage('wallet');
        return;
    }

    // Простое подтверждение
    const confirmMessage = `Купить долю в ${car.name} за $${car.price}?`;

    showConfirm(confirmMessage, async () => {
        console.log('✅ Purchase confirmed, processing...');
        await processCarPurchase(car);
    });
}

// НОВАЯ: Упрощенный процесс покупки
async function processCarPurchase(car) {
    try {
        showAlert('🔄 Обработка покупки...');

        const result = await apiPurchaseCar(state.userData.id, car.id);
        console.log('📦 Purchase result:', result);

        if (result && result.success) {
            await handleSuccessfulPurchase(car);
        } else {
            showAlert(`❌ ${result?.error || 'Ошибка при покупке'}`);
        }
    } catch (error) {
        console.error('💥 Purchase error:', error);
        showAlert('❌ Ошибка сети');
    }
}

// НОВАЯ: Обработка успешной покупки
async function handleSuccessfulPurchase(car) {
    // Немедленно обновляем интерфейс
    state.userBalance -= car.price;

    // Добавляем автомобиль
    const newCar = {
        id: Date.now(),
        user_id: state.userData.id,
        car_id: car.id,
        shares: 1,
        purchase_price: car.price,
        purchase_date: new Date().toISOString(),
        total_earnings: 0,
        is_active: true,
        name: car.name,
        image: car.image
    };

    state.myCars.push(newCar);
    state.userCars = state.myCars.length;

    // Добавляем транзакцию
    state.recentActivities.unshift({
        type: "purchase",
        title: `Покупка ${car.name}`,
        date: new Date().toLocaleDateString('ru-RU'),
        amount: -car.price,
        car_id: car.id
    });

    // Показываем успех
    showAlert(`✅ Успешно! ${car.name} добавлен в ваш флот.`);

    // Обновляем ВСЕ данные
    await loadRealUserData();
    updateUI();

    // Переходим на главную
    setTimeout(() => showPage('dashboard'), 1000);
}
// Вывод средств
async function withdrawFunds() {
    console.log('Withdraw button clicked, balance:', state.userBalance);
    
    if (!state.userData) {
        showAlert('Пользователь не найден');
        return;
    }

    if (state.userBalance <= 0) {
        showAlert('На балансе нет средств для вывода');
        return;
    }

    // Показываем простой confirm вместо popup
    showConfirm(
        `Доступно: $${state.userBalance.toFixed(2)}\nПерейти к форме вывода?`,
        () => {
            showWithdrawForm();
        },
        () => {
            console.log('Withdrawal cancelled');
        }
    );
}

// Универсальная функция для показа подтверждения
// Универсальная функция для показа подтверждения
function showConfirm(message, confirmCallback, cancelCallback) {
    console.log('Showing confirm:', message);

    if (window.Telegram?.WebApp?.showConfirm) {
        tg.showConfirm(message, (result) => {
            console.log('Confirm result:', result);
            if (result === 'yes') {
                confirmCallback();
            } else {
                cancelCallback?.();
            }
        });
    } else {
        // Fallback для старых версий
        console.log('Using fallback confirm');
        if (confirm(message)) {
            confirmCallback();
        } else {
            cancelCallback?.();
        }
    }
}

// Универсальная функция для показа alert
function showAlert(message) {
    if (window.Telegram?.WebApp?.showAlert) {
        tg.showAlert(message);
    } else {
        alert(message);
    }
}

function showAlert(message) {
    if (window.Telegram?.WebApp?.showAlert) {
        tg.showAlert(message);
    } else {
        alert(message);
    }
}

// Показать информацию
function showInfo(type) {
    const contentId = `${type}-content`;
    const contentElement = document.getElementById(contentId);
    const arrowElement = document.querySelector(`[data-info-type="${type}"] .info-arrow`);
    
    if (contentElement && arrowElement) {
        if (contentElement.style.display === 'none') {
            // Раскрываем контент
            contentElement.style.display = 'block';
            arrowElement.style.transform = 'rotate(90deg)';
            arrowElement.style.transition = 'transform 0.3s';
        } else {
            // Скрываем контент
            contentElement.style.display = 'none';
            arrowElement.style.transform = 'rotate(0deg)';
        }
    }
}

// Обновление UI
function updateUI() {
    console.log('Updating UI, balance:', state.userBalance);

    // Обновляем балансы ВСЕХ элементов
    const balanceElements = document.querySelectorAll('.balance-amount, .balance-amount-large');
    balanceElements.forEach(element => {
        element.textContent = `$${state.userBalance.toFixed(2)}`;
        console.log('Updated balance element:', element.textContent);
    });

    // Перерисовываем диаграмму
    if (state.currentPage === 'dashboard') {
        initFleetChart();
    }

    // Обновляем контент страницы
    updatePageContent();

    // Обновляем имя пользователя в профиле
    displayTelegramUserInfo();

    console.log('UI update completed');
}

function updatePageContent() {
    switch (state.currentPage) {
        case 'dashboard':
            if (state.activeTab === 'info') {
                updateDashboardContent();
            } else if (state.activeTab === 'fleet') {
                updateFleetContent();
            }
            break;
        case 'catalog':
            updateCatalogContent();
            break;
        case 'wallet':
            updateWalletContent();
            break;
    }
}

// Добавьте эту функцию в script.js
function startIncomeChecker() {
    // Проверяем доступный доход каждые 30 секунд
    setInterval(async () => {
        if (state.userData && state.userCars > 0) {
            await checkAvailableIncome();
        }
    }, 30000); // 30 секунд

    console.log('✅ Income checker started (checks every 30 seconds)');
}

function handleImageError(imgElement, carName) {
    console.warn(`Не удалось загрузить изображение для ${carName}:`, imgElement.src);

    // Создаем fallback с иконкой и названием
    const fallback = document.createElement('div');
    fallback.className = 'car-image-fallback';
    fallback.style.cssText = `
        width: 100%;
        height: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        background: #2A2A2A;
        border-radius: 12px;
        color: #666;
    `;
    fallback.innerHTML = `
        <div style="font-size: 48px; margin-bottom: 8px;">🚗</div>
        <div style="font-size: 12px; font-weight: 600; text-align: center;">${carName}</div>
    `;

    // Заменяем изображение fallback'ом
    imgElement.style.display = 'none';

    // Проверяем, не добавлен ли уже fallback
    if (!imgElement.parentNode.querySelector('.car-image-fallback')) {
        imgElement.parentNode.appendChild(fallback);
    }
}

// Добавим обработку реферальных ссылок при запуске
function checkForReferral() {
    const tg = window.Telegram?.WebApp;
    if (tg) {
        const initData = tg.initData;
        if (initData) {
            const params = new URLSearchParams(initData);
            const startParam = params.get('start');

            if (startParam && startParam.startsWith('ref_')) {
                const referralCode = startParam.replace('ref_', '');
                console.log('Реферальный код найден:', referralCode);

                // Сохраняем код для использования при регистрации
                localStorage.setItem('referral_code', referralCode);
            }
        }
    }
}

// Вызовем проверку при инициализации
document.addEventListener('DOMContentLoaded', function() {
    checkForReferral();
    initializeApp();
});

// Обновленная функция checkAndProcessReferral
function checkAndProcessReferral() {
    try {
        // Проверяем параметр startapp из URL (например: ?startapp=ref_ABC123)
        const urlParams = new URLSearchParams(window.location.search);
        const startappParam = urlParams.get('startapp');

        if (startappParam && startappParam.startsWith('ref_')) {
            console.log('🎯 Найден реферальный код в URL (startapp):', startappParam);
            localStorage.setItem('referral_code', startappParam);
            return startappParam;
        }

        // Также проверяем Telegram Web App параметры (как раньше)
        const tg = window.Telegram?.WebApp;
        if (!tg) return null;

        const initData = tg.initData;
        if (!initData) return null;

        const params = new URLSearchParams(initData);
        const startParam = tg.startParam || params.get('start_param');

        if (startParam && startParam.startsWith('ref_')) {
            console.log('🎯 Найден реферальный код в Telegram:', startParam);
            localStorage.setItem('referral_code', startParam);
            return startParam;
        }

    } catch (error) {
        console.error('Ошибка обработки реферального параметра:', error);
    }

    return null;
}

// Упрощенная и рабочая функция goBack
function goBack() {
    console.log('Нажата кнопка назад, текущая страница:', state.currentPage);

    // СБРАСЫВАЕМ СКРОЛЛ ПЕРЕД ВОЗВРАТОМ
    resetScroll();

    const currentPage = document.querySelector('.page.active');
    if (currentPage) {
        currentPage.classList.remove('active');
        currentPage.style.display = 'none';
    }

    if (state.currentPage === 'car-details') {
        if (state.lastCarSource === 'fleet') {
            // Возвращаем в "Мой флот" и активируем вкладку
            const dashboardPage = document.getElementById('dashboard');
            if (dashboardPage) {
                dashboardPage.style.display = 'block';
                setTimeout(() => {
                    dashboardPage.classList.add('active');
                }, 10);
            }

            // Активируем вкладку fleet
            setTimeout(() => {
                document.querySelectorAll('.tab').forEach(tab => {
                    tab.classList.remove('active');
                });
                document.querySelectorAll('.tab-content').forEach(content => {
                    content.classList.remove('active');
                });
                document.querySelector('.tab:nth-child(2)').classList.add('active');
                document.getElementById('fleet-content').classList.add('active');
                state.activeTab = 'fleet';
                updateFleetContent();
            }, 20);

        } else {
            // Возвращаем в каталог
            const catalogPage = document.getElementById('catalog');
            if (catalogPage) {
                catalogPage.style.display = 'block';
                setTimeout(() => {
                    catalogPage.classList.add('active');
                }, 10);
                updateCatalogContent();
            }
        }
        state.currentCarId = null;
        state.lastCarSource = null;
        state.currentPage = state.lastCarSource === 'fleet' ? 'dashboard' : 'catalog';

    } else if (state.currentPage === 'catalog' || state.currentPage === 'wallet' || state.currentPage === 'profile' || state.currentPage === 'referrals') {
        const dashboardPage = document.getElementById('dashboard');
        if (dashboardPage) {
            dashboardPage.style.display = 'block';
            setTimeout(() => {
                dashboardPage.classList.add('active');
            }, 10);
        }
        state.currentPage = 'dashboard';
    } else {
        const dashboardPage = document.getElementById('dashboard');
        if (dashboardPage) {
            dashboardPage.style.display = 'block';
            setTimeout(() => {
                dashboardPage.classList.add('active');
            }, 10);
        }
        state.currentPage = 'dashboard';
    }

    // Обновляем навигацию
    setTimeout(() => {
        document.querySelectorAll('.nav-item').forEach((navItem, index) => {
            const pages = ['dashboard', 'catalog', 'wallet', 'referrals', 'profile'];
            if (pages[index] === state.currentPage) {
                navItem.classList.add('active');
            } else {
                navItem.classList.remove('active');
            }
        });
    }, 30);
}

// ЕДИНСТВЕННЫЙ блок инициализации
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM fully loaded');
    
    // Инициализируем приложение
    initializeApp();
    
    // Периодически проверяем и вешаем обработчики (на всякий случай)
    setInterval(() => {
        if (state.currentPage === 'catalog') {
            attachDirectPurchaseHandlers();
        }
    }, 2000);
});

// Функции для пополнения баланса (оставляем без изменений)
async function showCryptoModal() {
    if (isModalOpen) return;
    isModalOpen = true;

    try {
        const modal = createModal('Пополнение баланса');

        const content = document.createElement('div');
        content.innerHTML = `
            <div style="color: #CCC; margin-bottom: 20px; text-align: center;">
                <div style="font-size: 24px; font-weight: 800; color: #FFFFFF; margin-bottom: 8px;">
                    $${state.userBalance.toFixed(2)}
                </div>
                <div style="font-size: 14px; color: #CCC;">Текущий баланс</div>
            </div>

            <div style="display: flex; flex-direction: column; gap: 12px; margin-bottom: 20px;">
                <!-- Кнопка криптопополнения -->
                <button id="cryptoDepositBtn" style="
                    width: 100%;
                    padding: 18px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    border: none;
                    border-radius: 12px;
                    color: #FFFFFF;
                    font-weight: 700;
                    font-size: 16px;
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 10px;
                ">
                    <span style="font-size: 20px;">₿</span>
                    Пополнить криптовалютой
                </button>

                <!-- Кнопка демо-пополнения -->
                <button id="demoDepositBtn" style="
                    width: 100%;
                    padding: 18px;
                    background: #FFFFFF;
                    border: none;
                    border-radius: 12px;
                    color: #000000;
                    font-weight: 700;
                    font-size: 16px;
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 10px;
                ">
                    <span style="font-size: 20px;">⚡</span>
                    Демо-пополнение ($100)
                </button>
            </div>

            <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
                <div style="color: #CCC; font-size: 14px; text-align: center;">
                    💎 <strong>Криптопополнение</strong><br>
                    • Поддержка BTC, ETH, USDT, TON<br>
                    • Мин. сумма: $10<br>
                    • Средства зачисляются автоматически
                </div>
            </div>

            <button class="close-btn" style="
                width: 100%;
                padding: 12px;
                background: transparent;
                border: 1px solid #666;
                border-radius: 12px;
                color: #CCC;
            ">
                Отмена
            </button>
        `;

        // Обработчики событий
        content.querySelector('#cryptoDepositBtn').addEventListener('click', () => {
            closeModal();
            showCryptoCurrencySelection();
        });

        content.querySelector('#demoDepositBtn').addEventListener('click', () => {
            closeModal();
            addDemoFunds();
        });

        content.querySelector('.close-btn').addEventListener('click', () => {
            closeModal();
        });

        modal.querySelector('.modal-content').appendChild(content);
        document.body.appendChild(modal);
        currentModal = modal;

    } catch (error) {
        console.error('Error showing crypto modal:', error);
        showAlert('Ошибка открытия меню пополнения');
        isModalOpen = false;
    }
}

function showCryptoCurrencySelection() {
    try {
        const modal = createModal('Выберите способ пополнения');

        const supportedCurrencies = [
            // USDT сети - минимальная сумма $12
            {
                code: 'usdt_tron',
                name: 'USDT (TRON)',
                min_amount: 12,
                description: 'TRC20 сеть • Низкие комиссии',
                recommendation: true
            },
            {
                code: 'usdt_ton',
                name: 'USDT (TON)',
                min_amount: 12,
                description: 'TON сеть • Очень быстро',
                recommendation: true
            },
            {
                code: 'usdt_bep20',
                name: 'USDT (BEP-20)',
                min_amount: 12,
                description: 'BSC сеть • Быстро'
            },

            // Нативные токены - минимальная сумма $10
            {
                code: 'ton',
                name: 'TON Coin',
                min_amount: 10,
                description: 'Нативный TON • Отлично для Telegram'
            },
            {
                code: 'trx',
                name: 'TRON (TRX)',
                min_amount: 10,
                description: 'Нативный TRON • Низкие комиссии'
            },
            {
                code: 'btc',
                name: 'Bitcoin (BTC)',
                min_amount: 10,
                description: 'Bitcoin • Надежно'
            }
        ];

        const content = document.createElement('div');
        content.innerHTML = `
            <div style="color: #CCC; margin-bottom: 20px; text-align: center;">
                <div style="font-size: 16px; font-weight: 600; margin-bottom: 8px;">
                    Выберите способ пополнения
                </div>
                <div style="font-size: 14px; color: #999;">
                    Минимальная сумма: $10 • Для USDT: $12 • Комиссия: 0%
                </div>
            </div>

            <div class="crypto-options" style="margin-bottom: 20px;">
                ${supportedCurrencies.map(currency => `
                    <div class="crypto-option" data-currency="${currency.code}" 
                         style="border: 2px solid ${currency.recommendation ? '#4CAF50' : '#333'}; 
                                border-radius: 12px; padding: 16px; 
                                margin-bottom: 12px; cursor: pointer; transition: all 0.2s;
                                background: #2A2A2A; position: relative;">
                        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                            <div style="display: flex; align-items: center; gap: 12px;">
                                <div style="font-size: 24px;">${getCurrencyIcon(currency.code)}</div>
                                <div>
                                    <div style="font-weight: 600; color: white; margin-bottom: 4px;">
                                        ${currency.name}
                                    </div>
                                    <div style="font-size: 12px; color: #CCC;">
                                        ${currency.description}
                                    </div>
                                </div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 12px; color: #CCC;">Мин: $${currency.min_amount}</div>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>

            <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
                <div style="color: #CCC; font-size: 12px;">
                    💡 <strong>Советы по выбору:</strong><br>
                    • <strong>USDT (TRON)</strong> - лучший баланс скорости и цены<br>
                    • <strong>USDT (TON)</strong> - максимальная скорость для пользователей Telegram<br>
                    • <strong>TON Coin</strong> - отлично если у вас уже есть TON<br>
                    • <strong>BTC</strong> - для крупных сумм и долгосрочного хранения
                </div>
            </div>

            <button class="close-btn" style="
                width: 100%;
                padding: 12px;
                background: transparent;
                border: 1px solid #666;
                border-radius: 12px;
                color: #CCC;">
                Назад
            </button>
        `;

        // Обработчики для выбора валюты
        content.querySelectorAll('.crypto-option').forEach(option => {
            option.addEventListener('click', function() {
                const currency = this.getAttribute('data-currency');
                closeModal();
                showCryptoAmountInput(currency);
            });
        });

        content.querySelector('.close-btn').addEventListener('click', () => {
            closeModal();
            showCryptoModal();
        });

        modal.querySelector('.modal-content').appendChild(content);
        document.body.appendChild(modal);
        currentModal = modal;

    } catch (error) {
        console.error('Error showing currencies:', error);
        showAlert('Ошибка загрузки списка валют');
        closeModal();
    }
}

function getCurrencyIcon(currency) {
    const icons = {
        'usdt_tron': '💵',
        'usdt_ton': '💵',
        'usdt_bep20': '💵',
        'ton': '⚡',
        'trx': '🔴',
        'btc': '₿'
    };
    return icons[currency] || '💵';
}

function getCurrencyName(currency) {
    const names = {
        'usdt_tron': 'USDT (TRON)',
        'usdt_ton': 'USDT (TON)',
        'usdt_bep20': 'USDT (BEP-20)',
        'ton': 'TON Coin',
        'trx': 'TRON',
        'btc': 'Bitcoin'
    };
    return names[currency] || currency.toUpperCase();
}

function showCryptoAmountInput(currency) {
    const modal = createModal(`Пополнение ${currency.toUpperCase()}`);

    const minAmount = currency.toLowerCase().startsWith('usdt') ? 12 : 10;
    const defaultAmount = currency.toLowerCase().startsWith('usdt') ? 12 : 50;

    const content = document.createElement('div');
    content.innerHTML = `
        <div style="color: #CCC; margin-bottom: 20px; text-align: center;">
            <div style="font-size: 24px; margin-bottom: 8px;">${getCurrencyIcon(currency)}</div>
            <div style="font-size: 16px; font-weight: 600;">${getCurrencyName(currency)}</div>
            <div style="font-size: 12px; color: #999; margin-top: 4px;">
                ${currency.toUpperCase()}
            </div>
        </div>

        <div style="margin-bottom: 20px;">
            <div style="color: #CCC; margin-bottom: 8px; font-size: 14px;">
                Сумма пополнения ($)
            </div>
            <input type="number" id="cryptoAmount" 
                   value="${defaultAmount}" min="${minAmount}" max="1000" step="0.01"
                   style="width: 100%; padding: 16px; background: #2A2A2A; 
                          border: 1px solid #444; border-radius: 12px; 
                          color: white; font-size: 18px; text-align: center;"
                   placeholder="Введите сумму">
        </div>

        <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="color: #CCC;">Валюта:</span>
                <span style="color: #FFFFFF; font-weight: 600;">${getCurrencyName(currency)}</span>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="color: #CCC;">Минимум:</span>
                <span style="color: #FFFFFF; font-weight: 600;">$${minAmount}</span>
            </div>
        </div>

        <button id="createCryptoPayment" style="
            width: 100%;
            padding: 18px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            border-radius: 12px;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 16px;
            cursor: pointer;
            margin-bottom: 12px;">
            Продолжить
        </button>

        <button class="back-btn" style="
            width: 100%;
            padding: 12px;
            background: transparent;
            border: 1px solid #666;
            border-radius: 12px;
            color: #CCC;">
            Назад
        </button>
    `;

    content.querySelector('#createCryptoPayment').addEventListener('click', () => {
        const amount = parseFloat(content.querySelector('#cryptoAmount').value);

        // 🔥 ОКРУГЛЯЕМ до 2 знаков для удобства
        const roundedAmount = Math.round(amount * 100) / 100;
        
        if (amount !== roundedAmount) {
            showAlert(`💰 Сумма округлена: $${amount} → $${roundedAmount}\n\n` +
                     `NowPayments примет платеж с отклонением ±0.1%`);
        }

        const minAmount = currency.toLowerCase().startsWith('usdt') ? 12 : 10;

        if (!amount || amount < minAmount) {
            showAlert(`Минимальная сумма пополнения для ${getCurrencyName(currency)}: $${minAmount}`);
            return;
        }

        closeModal();
        createCryptoPayment(roundedAmount, currency); // Отправляем округленную сумму
    });

    content.querySelector('.back-btn').addEventListener('click', () => {
        closeModal();
        showCryptoCurrencySelection();
    });

    modal.querySelector('.modal-content').appendChild(content);
    document.body.appendChild(modal);
    currentModal = modal;

    setTimeout(() => {
        content.querySelector('#cryptoAmount').focus();
        content.querySelector('#cryptoAmount').select();
    }, 300);
}

async function createCryptoPayment(amount, currency) {
    try {
        if (!state.userData) {
            showAlert('❌ Пользователь не найден');
            return;
        }

        console.log('🔄 Creating crypto payment:', { amount, currency, userId: state.userData.id });

        // Показываем уведомление о начале процесса
        showAlert('🔄 Создание криптоплатежа...');

        const response = await fetch(`${API_BASE}/crypto/create-payment`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: state.userData.id,
                amount: amount,
                currency: currency
            })
        });

        console.log('📨 Crypto payment response status:', response.status);

        // Проверяем статус ответа
        if (!response.ok) {
            const errorText = await response.text();
            console.error('❌ HTTP error:', response.status, errorText);
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const result = await response.json();
        console.log('📦 Crypto payment result:', result);

        if (result.success) {
            console.log('✅ Crypto payment created successfully');
            // Закрываем предыдущие модальные окна
            closeModal();
            // Показываем адрес для пополнения
            showCryptoAddressModal(result);
        } else {
            console.error('❌ Crypto payment failed:', result.error);
            const errorMessage = result.error || 'Неизвестная ошибка при создании платежа';
            showAlert(`❌ Ошибка создания платежа: ${errorMessage}`);
        }

    } catch (error) {
        console.error('💥 Error creating crypto payment:', error);
        showAlert('❌ Ошибка создания платежа: ' + error.message);
    }
}

function handleCryptoPaymentError(error) {
    console.error('Crypto payment error:', error);

    if (error.message.includes('Failed to fetch')) {
        showAlert('❌ Ошибка сети. Проверьте подключение к интернету.');
    } else if (error.message.includes('HTTP error')) {
        showAlert('❌ Ошибка сервера. Попробуйте позже.');
    } else {
        showAlert('❌ Ошибка при создании платежа: ' + error.message);
    }
}

function showCryptoAddressModal(paymentInfo) {
    console.log('🔄 Showing crypto address modal:', paymentInfo);

    if (!paymentInfo.address) {
        console.error('❌ No address in payment info:', paymentInfo);
        showAlert('❌ Ошибка: не получен адрес для пополнения');
        return;
    }

    const modal = createModal('Адрес для пополнения');

    const currencyName = getCurrencyName(paymentInfo.currency);
    const currencyIcon = getCurrencyIcon(paymentInfo.currency);

    // Используем округленные суммы
    const displayAmount = paymentInfo.amount || paymentInfo.price_amount;
    const displayCurrency = paymentInfo.pay_currency || getCurrencyDisplaySymbol(paymentInfo.currency);

    const content = document.createElement('div');
    content.innerHTML = `
        <div style="color: #CCC; margin-bottom: 20px; text-align: center;">
            <div style="font-size: 24px; font-weight: 800; color: #FFFFFF; margin-bottom: 8px;">
                ~${displayAmount} ${displayCurrency}
            </div>
            <div style="font-size: 14px; color: #CCC;">
                ($${paymentInfo.price_amount})
            </div>
        </div>

        <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
                <div style="font-size: 24px;">${currencyIcon}</div>
                <div>
                    <div style="font-weight: 600; color: white;">${currencyName}</div>
                    <div style="font-size: 12px; color: #CCC;">${paymentInfo.network || paymentInfo.currency}</div>
                </div>
            </div>
        </div>
        
        <div class="address-container" style="
            background: #1A1A1A; 
            border: 2px solid #333; 
            border-radius: 12px; 
            padding: 20px; 
            margin: 20px 0; 
            word-break: break-all;
            text-align: center;
        ">
            <div style="color: #CCC; font-size: 12px; margin-bottom: 8px;">Адрес для пополнения:</div>
            <div class="address" style="
                color: white; 
                font-family: 'Courier New', monospace; 
                font-size: 14px; 
                line-height: 1.4;
                background: #2A2A2A;
                padding: 12px;
                border-radius: 8px;
                border: 1px solid #444;
            ">${paymentInfo.address}</div>
            <div class="copy-hint" style="color: #CCC; font-size: 12px; margin-top: 12px;">
                Нажмите на адрес для копирования
            </div>
        </div>
        
        ${paymentInfo.pay_qr || paymentInfo.qr_code ? `
        <div style="text-align: center; margin: 20px 0;">
            <div style="color: #CCC; font-size: 12px; margin-bottom: 8px;">QR-код для пополнения:</div>
            <img src="${paymentInfo.pay_qr || paymentInfo.qr_code}" alt="QR Code" style="max-width: 200px; border-radius: 8px;">
        </div>
        ` : ''}
        
        <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
            <div style="color: #FFFFFF; font-weight: 600; margin-bottom: 8px;">📋 Инструкция:</div>
            <div style="color: #CCC; font-size: 12px;">
                1. Отправьте <strong>ровно ${displayAmount} ${displayCurrency}</strong><br>
                2. Средства зачислятся автоматически после подтверждения в блокчейне
            </div>
        </div>
        
        <div style="display: flex; gap: 12px; margin-bottom: 12px;">
            <button class="copy-btn" style="
                flex: 1;
                padding: 16px;
                background: #666;
                border: none;
                border-radius: 12px;
                color: white;
                font-weight: 600;
                cursor: pointer;
            ">
                📋 Копировать адрес
            </button>
        </div>

        <button class="close-btn" style="
            width: 100%;
            padding: 12px;
            background: transparent;
            border: 1px solid #666;
            border-radius: 12px;
            color: #CCC;
            cursor: pointer;
        ">
            Закрыть
        </button>
    `;

    // Обработчики событий
    content.querySelector('.copy-btn').addEventListener('click', () => {
        copyToClipboard(paymentInfo.address);
    });

    // УБРАНО: кнопки check-status-btn нет в HTML, поэтому обработчик вызывал ошибку
    // content.querySelector('.check-status-btn').addEventListener('click', () => {
    //     if (paymentInfo.payment_id) {
    //         checkCryptoPaymentStatus(paymentInfo.payment_id);
    //     } else {
    //         showAlert('❌ ID платежа не найден');
    //     }
    // });

    content.querySelector('.address-container').addEventListener('click', () => {
        copyToClipboard(paymentInfo.address);
    });

    content.querySelector('.close-btn').addEventListener('click', () => {
        closeModal();
    });

    modal.querySelector('.modal-content').appendChild(content);
    document.body.appendChild(modal);
    currentModal = modal;

    console.log('✅ Crypto address modal shown with tolerance ±0.1%');
}

async function checkCryptoPaymentStatus(paymentId) {
    try {
        showAlert('🔄 Проверка статуса платежа...');

        const response = await fetch(`${API_BASE}/crypto/check-payment/${paymentId}`);
        const result = await response.json();

        if (result.status === 'completed' || result.status === 'finished') {
            showAlert('✅ Платеж подтвержден! Средства зачислены на баланс.');
            // Обновляем данные пользователя
            await loadRealUserData();
            closeModal();
        } else {
            showAlert('⏳ Платеж еще не подтвержден. Попробуйте позже.');
        }
    } catch (error) {
        console.error('Error checking payment status:', error);
        showAlert('❌ Ошибка проверки статуса платежа');
    }
}

function getCurrencyIcon(currency) {
    const icons = {
        'usdt_tron': '💵',
        'usdt_ton': '💵',
        'usdt_bep20': '💵',
        'ton': '⚡',
        'trx': '🔴',
        'btc': '₿'
    };
    return icons[currency] || '💵';
}

function getCurrencyName(currency) {
    const names = {
        'usdt_tron': 'USDT (TRON)',
        'usdt_ton': 'USDT (TON)',
        'usdt_bep20': 'USDT (BEP-20)',
        'ton': 'TON Coin',
        'trx': 'TRON',
        'btc': 'Bitcoin'
    };
    return names[currency] || currency.toUpperCase();
}

// Функции для работы с криптовалютой
let currentPaymentId = null;

async function copyToClipboard(text) {
    try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(text);
            tg.showAlert('✅ Адрес скопирован в буфер обмена!');
        } else {
            // Fallback для старых браузеров
            const textArea = document.createElement('textarea');
            textArea.value = text;
            textArea.style.position = 'fixed';
            textArea.style.opacity = '0';
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            tg.showAlert('✅ Адрес скопирован в буфер обмена!');
        }
    } catch (err) {
        console.error('Failed to copy: ', err);
        tg.showAlert('❌ Не удалось скопировать адрес');
    }
}

async function checkDepositStatus() {
    if (!currentPaymentId) return;

    try {
        showAlert('Проверка статуса платежа...');

        // Имитация проверки статуса
        setTimeout(() => {
            // В демо-режиме всегда успешный статус
            showAlert('✅ Баланс успешно пополнен!');

            // Обновляем баланс
            state.userBalance += 50;

            // Добавляем операцию в историю
            state.recentActivities.unshift({
                type: "deposit",
                title: `Пополнение баланса`,
                date: new Date().toLocaleDateString('ru-RU'),
                amount: 50,
                car_id: null
            });

            // Обновляем UI
            updateUI();
            updateWalletContent();

            closeModal();
        }, 1000);

    } catch (error) {
        console.error('Error checking deposit:', error);
        showAlert('Ошибка проверки статуса');
    }
}

// Обновленная функция вывода средств
async function withdrawFunds() {
    console.log('Withdraw button clicked');

    if (!state.userData) {
        tg.showAlert('Пользователь не найден');
        return;
    }

    if (state.userBalance <= 0) {
        tg.showAlert('На балансе нет средств для вывода');
        return;
    }

    // Сразу показываем простую форму вывода
    showWithdrawForm();
}

// Функция показа формы вывода
function showWithdrawForm() {
    // СБРАСЫВАЕМ СКРОЛЛ ПЕРЕД ПОКАЗОМ ФОРМЫ ВЫВОДА
    resetScroll();
    
    if (currentModal) {
        closeModal();
    }

    const modal = createModal('Вывод средств');

    const content = document.createElement('div');
    content.innerHTML = `
        <div style="color: #CCC; margin-bottom: 20px; text-align: center;">
            <div style="font-size: 24px; font-weight: 800; color: #FFFFFF; margin-bottom: 8px;">
                $${state.userBalance.toFixed(2)}
            </div>
            <div style="font-size: 14px; color: #CCC;">Доступно для вывода</div>
        </div>

        <div style="margin-bottom: 20px;">
            <div style="font-size: 14px; color: #CCC; margin-bottom: 8px;">Сумма вывода ($)</div>
            <input type="number" id="withdrawAmount" 
                   value="${state.userBalance.toFixed(2)}" 
                   min="1" max="${state.userBalance}"
                   step="0.01"
                   style="width: 100%; padding: 16px; background: #2A2A2A; border: 1px solid #444; border-radius: 12px; color: white; font-size: 16px;">
        </div>

        <div style="margin-bottom: 20px;">
            <div style="font-size: 14px; color: #CCC; margin-bottom: 8px;">Адрес USDT (TON)</div>
            <input type="text" id="withdrawAddress" 
                   placeholder="Введите адрес кошелька"
                   style="width: 100%; padding: 16px; background: #2A2A2A; border: 1px solid #444; border-radius: 12px; color: white; font-size: 14px;">
        </div>

        <div style="background: #2A2A2A; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="color: #CCC;">Комиссия:</span>
                <span style="color: #FFFFFF; font-weight: 600;">$1.00</span>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <span style="color: #CCC;">К получению:</span>
                <span style="color: #00FF00; font-weight: 600;" id="netAmount">$${(state.userBalance - 1).toFixed(2)}</span>
            </div>
        </div>

        <button id="submitWithdraw" style="
            width: 100%;
            padding: 18px;
            background: #FFFFFF;
            border: none;
            border-radius: 12px;
            color: #000000;
            font-weight: 700;
            font-size: 16px;
            cursor: pointer;
            margin-bottom: 12px;
        ">
            Вывести средства
        </button>

        <button class="close-btn" style="
            width: 100%;
            padding: 12px;
            background: transparent;
            border: 1px solid #666;
            border-radius: 12px;
            color: #CCC;
        ">
            Отмена
        </button>
    `;

    // Обновление суммы при изменении
    const amountInput = content.querySelector('#withdrawAmount');
    const netAmountElement = content.querySelector('#netAmount');

    amountInput.addEventListener('input', function() {
        const amount = parseFloat(this.value) || 0;
        const maxAmount = state.userBalance;
        const fee = 1.00; // Фиксированная комиссия $1

        if (amount > maxAmount) {
            this.value = maxAmount.toFixed(2);
        }

        const netAmount = Math.max(0, (parseFloat(this.value) || 0) - fee);
        netAmountElement.textContent = `$${netAmount.toFixed(2)}`;

        // Активируем/деактивируем кнопку
        const submitBtn = content.querySelector('#submitWithdraw');
        if (netAmount > 0 && content.querySelector('#withdrawAddress').value.trim()) {
            submitBtn.style.opacity = '1';
            submitBtn.style.cursor = 'pointer';
        } else {
            submitBtn.style.opacity = '0.5';
            submitBtn.style.cursor = 'not-allowed';
        }
    });

    // Проверка адреса
    const addressInput = content.querySelector('#withdrawAddress');
    addressInput.addEventListener('input', function() {
        const submitBtn = content.querySelector('#submitWithdraw');
        const amount = parseFloat(amountInput.value) || 0;
        const netAmount = Math.max(0, amount - 1);

        if (netAmount > 0 && this.value.trim()) {
            submitBtn.style.opacity = '1';
            submitBtn.style.cursor = 'pointer';
        } else {
            submitBtn.style.opacity = '0.5';
            submitBtn.style.cursor = 'not-allowed';
        }
    });

    // Обработчик отправки
    content.querySelector('#submitWithdraw').addEventListener('click', function() {
        const amount = parseFloat(amountInput.value) || 0;
        const address = addressInput.value.trim();

        if (amount <= 0) {
            tg.showAlert('Введите корректную сумму');
            return;
        }

        if (amount > state.userBalance) {
            tg.showAlert('Недостаточно средств на балансе');
            return;
        }

        if (!address) {
            tg.showAlert('Введите адрес кошелька');
            return;
        }

        if (!isValidAddress(address)) {
            tg.showAlert('Введите корректный адрес USDT (TON)');
            return;
        }

        processWithdrawal(amount, address);
    });

    content.querySelector('.close-btn').addEventListener('click', () => {
        closeModal();
    });

    modal.querySelector('.modal-content').appendChild(content);
    document.body.appendChild(modal);
    currentModal = modal;

    // Фокусируемся на поле адреса
    setTimeout(() => {
        addressInput.focus();
    }, 300);
}

function isValidAddress(address) {
    return address && address.length > 10 && address.includes('UQ');
}

// ОБНОВЛЕННАЯ ФУНКЦИЯ ВЫВОДА СРЕДСТВ
async function processWithdrawal(amount, address) {
    try {
        console.log('🔄 Starting withdrawal process:', { amount, address });
        
        closeModal();
        showAlert('🔄 Обработка заявки на вывод...');
        
        const fee = 1.00;
        const netAmount = amount - fee;

        if (netAmount <= 0) {
            showAlert('❌ Сумма вывода слишком мала после комиссии $1.00');
            return;
        }

        // Формируем данные для отправки
        const withdrawalData = {
            telegram_id: state.userData.telegram_id,
            username: state.userData.username || 'без username',
            first_name: state.userData.first_name || 'без имени',
            amount: amount,
            net_amount: netAmount,
            fee: fee,
            address: address,
            old_balance: state.userBalance  // Текущий баланс перед выводом
        };
        
        console.log('📤 Sending withdrawal data:', withdrawalData);
        
        // Отправляем запрос на сервер
        const response = await fetch(`${API_BASE}/withdrawal/create`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(withdrawalData)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        console.log('📦 Server response:', result);
        
        if (result.success) {
            // ОБНОВЛЯЕМ БАЛАНС ИЗ ОТВЕТА СЕРВЕРА
            state.userBalance = result.new_balance;
            
            // Добавляем транзакцию
            const withdrawalTransaction = {
                type: "withdrawal",
                title: `Вывод на ${address.substring(0, 8)}...`,
                date: new Date().toLocaleDateString('ru-RU'),
                amount: -amount,
                car_id: null,
                address: address,
                net_amount: netAmount,
                fee: fee,
                timestamp: new Date().toISOString(),
                status: 'pending'
            };
            
            state.recentActivities.unshift(withdrawalTransaction);
            state.allTransactions.unshift(withdrawalTransaction);
            state.financialTransactions.unshift(withdrawalTransaction);
            
            // ОБНОВЛЯЕМ ИНТЕРФЕЙС С НОВЫМ БАЛАНСОМ
            updateAllInterfaces();
            
            // Показываем успех
            showAlert(`✅ Заявка на вывод #${result.withdrawal_id} создана!\n\n` +
                     `💰 Сумма: $${amount.toFixed(2)}\n` +
                     `💸 Комиссия: $${fee.toFixed(2)}\n` +
                     `💳 К получению: $${netAmount.toFixed(2)}\n` +
                     `📊 Новый баланс: $${result.new_balance.toFixed(2)}\n\n` +
                     `📨 Уведомление отправлено администратору.\n` +
                     `⏳ Средства поступят в течение 24 часов.`);
            
            // Загружаем обновленные данные с сервера
            setTimeout(() => {
                loadRealUserData();
            }, 1000);
            
        } else {
            showAlert(`❌ Ошибка: ${result.error || 'Неизвестная ошибка'}`);
        }
        
    } catch (error) {
        console.error('💥 Process withdrawal error:', error);
        showAlert('❌ Ошибка сети при создании заявки');
    }
}

function initializeInfoToggles() {
    // Вешаем обработчики на кнопки информации
    document.querySelectorAll('.toggle-info').forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            
            const infoType = this.getAttribute('data-info-type');
            if (infoType) {
                showInfo(infoType);
            }
        });
    });
}

// Вспомогательные функции
// Улучшенная функция createModal
function createModal(title) {
    const modal = document.createElement('div');
    modal.className = 'crypto-modal';
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.95);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
        padding: 20px;
    `;

    modal.innerHTML = `
        <div class="modal-content" style="
            background: #1A1A1A;
            border: 1px solid #333;
            border-radius: 16px;
            padding: 24px;
            max-width: 400px;
            width: 100%;
            max-height: 80vh;
            overflow-y: auto;
        ">
            <h3 style="color: white; margin-bottom: 20px; text-align: center;">${title}</h3>
        </div>
    `;

    // Закрытие по клику на фон
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            closeModal();
        }
    });

    return modal;
}

function closeModal() {
    if (currentModal) {
        currentModal.remove();
        currentModal = null;
    }
    isModalOpen = false;
}

function showLoading(message) {
    // Простой индикатор загрузки
    tg.showPopup({
        title: 'Загрузка',
        message: message,
        buttons: []
    }, () => {});
    
    // Автоматически закрываем через 3 секунды на всякий случай
    setTimeout(() => {
        // try-catch для избежания ошибок если popup уже закрыт
        try {
            // В реальном приложении здесь нужно использовать правильный метод закрытия
        } catch (e) {}
    }, 3000);
}

function hideLoading() {
    // В Telegram Web App нет прямого метода скрытия popup
    // Обычно он закрывается автоматически при новом вызове showPopup или действии пользователя
}

// Загрузка данных пользователя из Telegram
function loadUserData() {
    if (window.Telegram?.WebApp) {
        const user = Telegram.WebApp.initDataUnsafe?.user;
        if (user) {
            // Аватар
            const avatar = document.getElementById('user-avatar');
            if (user.photo_url && avatar) {
                avatar.src = user.photo_url;
                avatar.style.display = 'block';
            }
        }
    }
}

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 DOM fully loaded - Starting app initialization');
    
    // 1. Проверка элементов загрузки
    checkLoadingElements();
    
    // 2. Проверка реферальных параметров
    checkForReferral();
    
    // 3. Инициализация приложения (ГЛАВНЫЙ ВЫЗОВ)
    initializeApp();
    
    // 4. Инициализация системы покупок
    initializeSimplePurchaseSystem();
    
    // 5. Периодическая проверка кнопки в деталях автомобиля
    setInterval(() => {
        if (state.currentPage === 'car-details' && state.currentCarId) {
            checkAndFixCarDetailsButton();
        }
    }, 1000);
    
    // 6. Загрузка данных пользователя из Telegram
    loadUserData();
});

document.addEventListener('click', function(e) {
    const target = e.target;

    // Обработка кнопки покупки в деталях автомобиля
    if (target.classList.contains('action-btn') &&
        target.classList.contains('buy') &&
        !target.classList.contains('disabled') &&
        document.getElementById('car-details').classList.contains('active')) {

        e.preventDefault();
        e.stopPropagation();

        if (state.currentCarId) {
            console.log('🌐 Global handler: Buy in details for car:', state.currentCarId);
            handleDirectPurchase(state.currentCarId);
        }
    }
}, true); // Используем capture phase