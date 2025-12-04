document.getElementById('userForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const username = document.getElementById('username').value;
    const loading = document.getElementById('loading');
    const error = document.getElementById('error');
    const userInfo = document.getElementById('userInfo');

    // Reset and show loading
    error.classList.add('d-none');
    userInfo.classList.add('d-none');
    loading.classList.remove('d-none');

    try {
        const response = await fetch('/get_user_info', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: `username=${encodeURIComponent(username)}`
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Failed to fetch user information');
        }

        // Update UI with user information
        document.getElementById('displayName').textContent = data.display_name;
        document.getElementById('username-display').textContent = `@${data.username}`;
        document.getElementById('createdAt').textContent = data.created_at;
        document.getElementById('friendCount').textContent = data.friend_count;
        document.getElementById('status').textContent = data.is_banned ? 'Banned' : 'Active';
        document.getElementById('status').className = data.is_banned ? 'text-danger' : 'text-success';
        document.getElementById('description').textContent = data.description || 'No description';

        // Update premium badge
        const premiumBadge = document.getElementById('premium-badge');
        if (data.has_premium) {
            premiumBadge.classList.remove('d-none');
        } else {
            premiumBadge.classList.add('d-none');
        }

        // Update profile link
        const profileLink = document.getElementById('profileLink');
        profileLink.href = data.profile_url;
        profileLink.textContent = `@${data.username}'s Profile`;

        // Update presence information
        const lastOnline = document.getElementById('lastOnline');
        const presence = document.getElementById('presence');

        if (data.presence.last_online) {
            const lastOnlineDate = new Date(data.presence.last_online);
            lastOnline.textContent = lastOnlineDate.toLocaleString();
        } else {
            lastOnline.textContent = 'Unknown';
        }

        // Convert presence type to readable status
        const presenceTypes = {
            0: 'Offline',
            1: 'Online',
            2: 'In Game',
            3: 'In Studio',
            4: 'Online Mobile'
        };
        presence.textContent = presenceTypes[data.presence.user_presence_type] || 'Unknown';
        presence.className = data.presence.user_presence_type === 0 ? 'text-muted' : 'text-success';

        // Update previous usernames
        const previousNames = document.getElementById('previousNames');
        if (data.previous_usernames && data.previous_usernames.length > 0) {
            previousNames.textContent = data.previous_usernames.join(', ');
        } else {
            previousNames.textContent = 'No previous usernames';
        }

        // Update friends list
        const friendsList = document.getElementById('friendsList');
        friendsList.innerHTML = '';
        if (data.friends && data.friends.length > 0) {
            data.friends.forEach(friend => {
                const li = document.createElement('li');
                li.className = 'list-group-item bg-dark';
                li.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-1">${friend.display_name || friend.username}</h6>
                            <small class="text-muted">@${friend.username}</small>
                        </div>
                        <span class="badge ${friend.is_online ? 'bg-success' : 'bg-secondary'}">${friend.is_online ? 'Online' : 'Offline'}</span>
                    </div>
                `;
                friendsList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item bg-dark text-muted';
            li.textContent = 'No friends found';
            friendsList.appendChild(li);
        }

        // Update limiteds information
        document.getElementById('totalValue').textContent = `R$ ${data.limiteds.total_value.toLocaleString()}`;
        document.getElementById('totalItems').textContent = data.limiteds.total_items;

        // Update valuable items
        const valuableItemsList = document.getElementById('valuableItems');
        valuableItemsList.innerHTML = '';
        if (data.limiteds.valuable_items && data.limiteds.valuable_items.length > 0) {
            data.limiteds.valuable_items.forEach(item => {
                const li = document.createElement('li');
                li.className = 'list-group-item bg-dark';
                li.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-1">${item.name}</h6>
                            <small class="text-muted">Serial #${item.serial_number || 'N/A'}</small>
                        </div>
                        <span class="badge bg-success">R$ ${item.recent_price.toLocaleString()}</span>
                    </div>
                `;
                valuableItemsList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item bg-dark text-muted';
            li.textContent = 'No limited items found';
            valuableItemsList.appendChild(li);
        }

        // Update badges
        const badgesList = document.getElementById('badgesList');
        badgesList.innerHTML = '';
        if (data.recent_badges && data.recent_badges.length > 0) {
            data.recent_badges.forEach(badge => {
                const li = document.createElement('li');
                li.className = 'list-group-item bg-dark';
                const awardDate = badge.awarded_date ? new Date(badge.awarded_date).toLocaleDateString() : 'Unknown';
                li.innerHTML = `
                    <h5 class="mb-1"><i class="fa fa-certificate text-warning"></i> ${badge.name}</h5>
                    <p class="mb-1">${badge.description}</p>
                    <small class="text-muted">Awarded: ${awardDate}</small>
                `;
                badgesList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item bg-dark text-muted';
            li.textContent = 'No recent badges';
            badgesList.appendChild(li);
        }

        // Update social links
        const socialLinks = document.getElementById('socialLinks');
        socialLinks.innerHTML = '';
        if (data.social_links && data.social_links.length > 0) {
            data.social_links.forEach(link => {
                const li = document.createElement('li');
                li.className = 'list-group-item bg-dark';
                li.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-1">${link.title}</h6>
                            <small class="text-muted">${link.type}</small>
                        </div>
                        <a href="${link.url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-primary">
                            <i class="fa fa-external-link"></i> Visit
                        </a>
                    </div>
                `;
                socialLinks.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item bg-dark text-muted';
            li.textContent = 'No social links found';
            socialLinks.appendChild(li);
        }

        // Update owned groups
        const groupsList = document.getElementById('ownedGroups');
        groupsList.innerHTML = '';
        if (data.owned_groups.length > 0) {
            data.owned_groups.forEach(group => {
                const li = document.createElement('li');
                li.className = 'list-group-item bg-dark';
                li.textContent = group;
                groupsList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.className = 'list-group-item bg-dark text-muted';
            li.textContent = 'No owned groups';
            groupsList.appendChild(li);
        }

        // Show the first section (Basic Info) by default and set its button as active
        const sections = ['limiteds', 'badges', 'groups', 'friends', 'social'];
        sections.forEach(section => {
            document.getElementById(section).classList.add('d-none');
        });
        document.querySelector('[data-section="basicInfo"]').classList.add('active');

        // Add click event listeners to section buttons
        document.querySelectorAll('[data-section]').forEach(button => {
            button.addEventListener('click', () => {
                // Hide all sections and remove active class from all buttons
                document.querySelectorAll('.info-section').forEach(section => {
                    section.classList.add('d-none');
                });
                document.querySelectorAll('[data-section]').forEach(btn => {
                    btn.classList.remove('active');
                });

                // Show selected section and set button as active
                const sectionId = button.getAttribute('data-section');
                document.getElementById(sectionId).classList.remove('d-none');
                button.classList.add('active');
            });
        });

        userInfo.classList.remove('d-none');
    } catch (err) {
        error.textContent = err.message;
        error.classList.remove('d-none');
    } finally {
        loading.classList.add('d-none');
    }
});