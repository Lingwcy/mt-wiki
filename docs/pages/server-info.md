# 🖥️ 服务器信息

## 🔧 基本配置

<div class="server-info-grid fade-in">
  <div class="server-info-card">
    <div class="card-header">🎮 基本信息</div>
    <div class="card-body">
      <table>
        <tbody>
          <tr>
            <td>📋 版本</td>
            <td><code class="badge badge-green">26.2</code></td>
          </tr>
          <tr>
            <td>💀 难度</td>
            <td><code class="badge badge-red">困难</code></td>
          </tr>
          <tr>
            <td>🔑 是否需要正版</td>
            <td><code class="badge badge-gray">否</code></td>
          </tr>
          <tr>
            <td>📝 是否需要白名单</td>
            <td><code class="badge badge-gray">否</code></td>
          </tr>
          <tr>
            <td>⚙️ 服务端类型</td>
            <td><code class="badge badge-purple">Paper 26.2-121</code></td>
          </tr>
          <tr>
            <td>☕ Java 运行环境</td>
            <td><code class="badge badge-gray">Java 26</code></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</div>

## 🧩 当前插件

服务器当前运行 **Minecraft 26.2 / Paper 26.2-121**。下表结合服务器插件清单和当前运行状态整理；粘液科技已确认稳定运行。

| 分类 | 插件 | 版本 | 主要用途 |
|------|------|------|----------|
| 核心与兼容 | CMI | 9.8.7.7 | 综合管理、常用指令、传送与经济 |
| 核心与兼容 | CMILib | 1.5.9.6 | CMI 依赖库 |
| 核心与兼容 | LuckPerms | 5.5.59 | 权限管理 |
| 核心与兼容 | Vault | 1.7.3-CMI | 经济与权限桥接 |
| 核心与兼容 | nLogin | 2.0.19 | 离线账号登录 |
| 核心与兼容 | ViaVersion | 5.12.0-SNAPSHOT | 客户端协议兼容 |
| 核心与兼容 | ViaBackwards | 5.11.0 | 较旧客户端协议兼容 |
| 核心与兼容 | ProtocolLib | 5.5.0-SNAPSHOT-5a9afed | 数据包与插件兼容库 |
| 核心与兼容 | MiniMOTD | 2.2.3 | 服务器列表信息 |
| 核心与兼容 | voicechat | 2.6.18 | 近距离语音聊天 |
| 世界与保护 | Lands | 7.26.3 | 领地保护与管理 |
| 世界与保护 | WorldEdit | 7.4.3+7515-78babeb | 建筑编辑 |
| 世界与保护 | WorldGuard | 7.0.17+2370-e42d8bc | 世界与区域保护 |
| 世界与保护 | Multiverse-Core | 5.7.0 | 多世界管理 |
| 世界与保护 | Chunky | 1.5.3 | 区块预生成 |
| 世界与保护 | ChunkyBorder | 1.2.23 | 世界边界管理 |
| 世界与保护 | Citizens | 2.0.43-SNAPSHOT（build 4246） | NPC |
| 世界与保护 | CitizensGUI | 1.12 | NPC 交互界面 |
| 玩法与交互 | AuraSkills | 2.3.12 | 技能系统 |
| 玩法与交互 | AxPlayerWarps | 1.15.1 | 玩家传送点 |
| 玩法与交互 | CommandPanels | 3.23.4 | 菜单与交互面板 |
| 玩法与交互 | PlayerIntensify | 4.3.1 | 装备强化 |
| 玩法与交互 | QuickShop-Hikari | 6.2.0.11 | 箱子商店 |
| 玩法与交互 | Slimefun | 5.0.0-UNOFFICIAL | 粘液科技核心玩法（稳定运行） |
| 已安装但未正常启用 | PlaceholderAPI | 2.12.2 | 26.2 启动时加载失败，当前不可用 |
| 已安装但未正常启用 | EconomyShopGUI | 7.0.4 | 26.2 启动后因缺少可用实现而自动禁用 |

::: warning 26.2 兼容性提示

- `Lands 7.26.3` 的启动提示显示，上游支持范围目前到 26.1.0；插件虽然完成加载，但领地可视化等功能可能出现异常。
- `ProtocolLib`、`WorldEdit`、`AuraSkills` 使用的部分组件尚未声明完整支持 26.2；`voicechat` 已回退到 Spigot API 兼容模式，部分功能可能受限。
- 由 `EconomyShopGUI` 提供的系统商店当前不可视为稳定可用；`PlaceholderAPI` 也尚未成功加载。相关页面以游戏内实际状态为准。

:::

::: tip 统计口径

服务器插件目录中的历史配置目录、旧版 jar 或未被当前状态确认的插件，不代表对应功能一定可用。粘液科技目前稳定运行；魔法系统则已停用。

:::

## 📊 游戏设置

<div class="mc-card fade-in">
  <h3>⚠️ 重要游戏限制</h3>
  
  <div class="limit-info">
    <div class="limit-item">
      <span class="limit-icon">👁️</span>
      <span class="limit-title">最大视距：</span>
      <code class="badge badge-red">12区块</code>
      <span class="limit-note">（这项配置会随着玩家数量动态变化）</span>
    </div>
    <div class="limit-item">
      <span class="limit-icon">🔒</span>
      <span class="limit-title">单个IP最大限制注册数量：</span>
      <code class="badge badge-red">2</code>
    </div>
  </div>
  
  <div class="server-stats">
    <h3>📈 服务器性能</h3>
    <div class="stat-grid">
      <div class="stat-item">
        <div class="stat-icon">🧠</div>
        <div class="stat-label">内存</div>
        <div class="stat-value">32GB</div>
      </div>
      <div class="stat-item">
        <div class="stat-icon">💻</div>
        <div class="stat-label">CPU</div>
        <div class="stat-value">Ryzen 9 5950X</div>
      </div>
      <div class="stat-item">
        <div class="stat-icon">💾</div>
        <div class="stat-label">存储</div>
        <div class="stat-value">NVMe SSD</div>
      </div>
      <div class="stat-item">
        <div class="stat-icon">🔌</div>
        <div class="stat-label">网络</div>
        <div class="stat-value">杭州</div>
      </div>
    </div>
  </div>
</div>

<style>
/* 服务器信息页面特定样式 */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 1rem;
  margin-top: 1rem;
}

.stat-item {
  background: var(--vp-c-bg);
  border-radius: 8px;
  padding: 1rem;
  text-align: center;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  transition: transform 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-5px);
}

.stat-icon {
  font-size: 1.8rem;
  margin-bottom: 0.5rem;
}

.stat-label {
  font-size: 0.9rem;
  color: var(--vp-c-text-2);
  margin-bottom: 0.3rem;
}

.stat-value {
  font-weight: 600;
}

.server-stats {
  margin-top: 2rem;
}

.server-stats h3 {
  margin-bottom: 1rem;
}

.server-info-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  margin: 20px 0;
}

.server-info-card {
  border: 1px solid #ddd;
  border-radius: 8px;
  overflow: hidden;
  width: 100%;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.card-header {
  background-color: #f0f0f0;
  padding: 10px 15px;
  font-weight: bold;
  border-bottom: 1px solid #ddd;
}

.card-body {
  padding: 15px;
}

.card-body table {
  width: 100%;
}

.card-body td {
  padding: 8px 0;
}

.card-body td:first-child {
  font-weight: 500;
  width: 40%;
}

code.version-badge {
  background-color: #4CAF50;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

code.difficulty-badge {
  background-color: #f44336;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

code.mode-badge {
  background-color: #2196F3;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

code.server-badge {
  background-color: #9C27B0;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

code.yes-badge {
  background-color: #4CAF50;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

code.no-badge {
  background-color: #607D8B;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
}

.limit-info {
  padding: 10px;
}

.limit-item {
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

.limit-icon {
  margin-right: 10px;
  font-size: 1.2em;
}

.limit-title {
  font-weight: bold;
  margin-right: 5px;
}

.limit-value {
  background-color: #ff5252;
  color: white;
  padding: 3px 6px;
  border-radius: 4px;
  margin-right: 5px;
}
</style>
