# 创建魔笔应用

`ALIYUN::MOBI::App` 用于在指定工作空间下创建魔笔应用，适合需要产出应用资源、输出应用标识，或把应用输入与工作空间归属统一编排的场景。仅查询工作空间时不创建应用；本入口已核对资料中未见工作空间创建 ROS 资源，需要新建空间时先查[魔笔产品指南](https://help.aliyun.com/zh/mobi/)；是否已有对应 ROS 资源，以官方资源定义核对结果为准。

## 何时采用

- **已有单个工作空间 ID**：直接用 String 参数承载该 ID，并让 `AppWorkspaceId` 引用它。模板更简单，也避免查询结果为空或多项时的选择问题。
- **部署时才发现工作空间**：先用 `DATASOURCE::MOBI::Workspaces` 查询，再从 `WorkspaceIds` 列表选取一个 ID；选取、刷新和空结果处理见[查询并选择魔笔工作空间](knowledge://clouds/aliyun/products/mobi/mobi-workspace-query.md)。
- **需要表达应用形态**：使用可选属性 `AppType`。官方资源定义支持 `Web`（Web 应用）与 `Copilot`（Copilot 应用）；业务未要求时不要为了“补全”自动填写。
- **需要应用描述**：使用可选属性 `AppDescription`。它不改变应用归属或模板结构，仅在业务需要描述时写入。

## 输入与依赖

- `AppWorkspaceId`（必填，String）：应用所属工作空间 ID，必须是单个字符串。来自列表返回值时先选取一个元素；不要把整组工作空间 ID 或详情列表传入该属性。
- `AppName`（必填，String）：应用名称。
- `AppIcon`（必填，String）：应用图标，以标签（label）形式给出。官方默认标签为 `-1`，但该服务侧默认不改变 ROS 属性的必填性质，模板中仍须显式提供。
- `Template`（必填，Map）：应用模板，是对象而不是 JSON 字符串；常见做法是用 `Json` 类型参数承载并引用。官方子属性为 `ConnectionsContent`（连接器配置，必填）、`TemplateId`（应用模板编号，必填）和 `ActualParameters`（真实参数，可选）。官方 schema 将子属性标为 String，而示例中的 `ConnectionsContent` 呈现为连接器配置列表；实际结构以当前官方资源定义和产品控制台模板市场为准，不要凭 API/SDK 参数推断。
- `AppDescription`、`AppType`（可选，String）：仅在业务要求或调用方明确指定时写入。
- 在 `AppWorkspaceId` 中引用数据源返回值会形成隐式依赖，通常使查询先于应用执行；只有隐式依赖无法表达所需顺序或业务明确要求时，才补充 `DependsOn`，不要重复声明相同依赖。

## 输出与引用

`Fn::GetAtt` 可用属性：`AppDescription`、`AppIcon`、`AppId`、`AppName`、`AppType`、`AppWorkspaceId`、`CreateTime`、`ModifiedTime`。

- `AppId` 是应用编号，常用于 Outputs 暴露创建结果。
- 属性名必须属于 `ALIYUN::MOBI::App` 自身返回值，不能取工作空间数据源的 `WorkspaceIds` 或 `Workspaces`。
- 引用带条件的应用资源时，输出应使用相同条件；条件不成立时不要引用不存在的应用返回值。

## 易错边界

- 把 `Template` 写成字符串：目标类型是 `Map`，对象与字符串不能互换；子字段结构先按官方定义核对。
- 遗漏 `AppIcon`：默认标号 `-1` 不免除 ROS 必填输入。
- 把 `WorkspaceIds` 整列表当作 `AppWorkspaceId`：该属性只接受单个 ID，先选取一个元素。
- 使用 `AppType` 枚举外取值：官方定义为 `Web`、`Copilot`。
- 单个任务对应用形态、条件创建或环境的选择不得推广为产品全局规则；同一模板中其他资源仍按各自 schema 处理。

## 官方来源

- `ALIYUN::MOBI::App` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mobi-app
- 魔笔产品指南：https://help.aliyun.com/zh/mobi/
