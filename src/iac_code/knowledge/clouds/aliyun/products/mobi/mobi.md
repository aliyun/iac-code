# 多端低代码开发平台魔笔（MOBI）

魔笔是阿里云为云上开发者量身打造的 AI + 低代码驱动的应用开发平台，集成通义千问大模型，让开发更智能、应用更智能。产品能力与控制台操作以[魔笔产品指南](https://help.aliyun.com/zh/mobi/)为准。

本入口面向在阿里云 ROS 中编排当前已核对的两个资源类型：`ALIYUN::MOBI::App` 用于在已有工作空间下创建应用，`DATASOURCE::MOBI::Workspaces` 用于查询已有工作空间。其他 MOBI ROS 资源不在本入口范围内；采用前先核对官方资源 schema，不得凭 API/SDK 参数名推断 ROS 属性层级或产品范围。

## 核心选型

- **创建或交付应用**：选择 `ALIYUN::MOBI::App`。应用必须归属一个已有工作空间；必填输入、`Template` 子字段、可用输出和常见类型错误见[创建魔笔应用](knowledge://clouds/aliyun/products/mobi/mobi-app-creation.md)。
- **发现或输出工作空间**：选择 `DATASOURCE::MOBI::Workspaces`。它是只读数据源，不创建、修改或删除工作空间；返回值选取、刷新策略和过滤边界见[查询并选择魔笔工作空间](knowledge://clouds/aliyun/products/mobi/mobi-workspace-query.md)。
- **工作空间来源**：调用方已明确提供单个工作空间 ID 时直接复用该 ID，不为了“完整性”引入数据源；确需部署时发现空间，才先查询再选取单个 ID。该取舍同时影响依赖顺序和模板复杂度。
- **仅需要空间清单**：只声明数据源并输出 `WorkspaceIds` 或 `Workspaces`，不要顺手创建应用；需要新建工作空间时先查[魔笔产品指南](https://help.aliyun.com/zh/mobi/)，不能把数据源当作创建资源。

## 入口级边界

- `ALIYUN::MOBI::App` 的必填属性为 `AppIcon`、`AppName`、`AppWorkspaceId`、`Template`；`AppWorkspaceId` 必须是单个工作空间 ID 字符串。`Template` 为 `Map`，不要按字符串传入。字段细节和子属性判断放在创建应用专题。
- `DATASOURCE::MOBI::Workspaces` 无必填属性；顶层可用 `Fn::GetAtt` 返回值为 `WorkspaceIds` 与 `Workspaces`。若来自 `WorkspaceIds`，必须先选取单个元素再作为 `AppWorkspaceId`。
- `Fn::GetAtt` 的属性名必须属于第一元素所指定资源自身的返回属性列表，不得在应用与工作空间数据源之间混用。若资源带 `Condition`，引用其返回值的输出也应使用相同条件，避免条件不成立时引用不存在的资源。
- 本入口只整理资料核对与模板设计判断，不推断云端库存、权限、部署结果或运行时健康。单个任务对应用类型、刷新策略、条件或环境的选择只在该任务落实，不推广为 MOBI 产品全局限制。

## 官方来源

- 魔笔产品指南：https://help.aliyun.com/zh/mobi/
- `ALIYUN::MOBI::App` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mobi-app
- `DATASOURCE::MOBI::Workspaces` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-mobi-workspaces
