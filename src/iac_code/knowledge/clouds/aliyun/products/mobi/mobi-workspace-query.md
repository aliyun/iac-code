# 查询并选择魔笔工作空间

`DATASOURCE::MOBI::Workspaces` 用于查询已有魔笔工作空间，适合部署时发现工作空间 ID、向调用方输出空间清单，或为 `ALIYUN::MOBI::App` 提供归属空间。它是数据源资源，只读取信息，不创建、修改或删除工作空间。

## 何时采用

- **调用方已明确工作空间 ID**：不需要本资源。直接把单个 ID 作为 `ALIYUN::MOBI::App` 的 `AppWorkspaceId` 输入，避免多余查询和选择。
- **需要在模板内发现空间**：声明本数据源，读取 `WorkspaceIds` 或 `Workspaces`；用于创建应用时必须从结果中选取一个工作空间 ID。
- **只需要输出查询结果**：直接输出 `WorkspaceIds` 或 `Workspaces`，不要为了“完整性”添加应用资源。
- **需要新建或管理工作空间**：本资源不适用。当前入口已核对的官方资料未见对应 ROS 资源，先查[魔笔产品指南](https://help.aliyun.com/zh/mobi/)；未确认对应 ROS 资源前，不要用数据源或应用资源臆造创建链路。
- **需要按名称、创建时间等条件筛选**：当前已核对的官方摘要仅列出 `RefreshOptions`，未见名称等过滤字段。先核对官方 schema，不得凭 API/SDK 参数名推断 ROS 过滤属性。

## 查询输入与刷新

- 本数据源无必填属性；仅查询时可不写可选属性。如模板约定要求显式属性对象，`Properties` 可为空对象。
- `RefreshOptions`（可选，String）控制资源栈更新时数据源的刷新策略。官方摘要给出的取值为 `Always`、`Never`，其中 `Never` 表示更新堆栈时从不刷新数据源资源；完整刷新语义（含默认值）以官方资源定义为准。仅在业务需要控制更新行为时写入。
- 更新时是否重新读取空间清单会影响后续 `AppWorkspaceId` 的选择结果。查询结果为空或包含多项时，应明确业务选择规则，不要默认第一个元素必然存在。

## 返回值与选取

- `WorkspaceIds`（List）：空间 ID 列表。`AppWorkspaceId` 需要单个字符串，使用前必须选取一个元素；不要把整列表直接作为字符串属性值。
- `Workspaces`（List）：空间详情列表，已核对的官方资源定义给出的列表项字段包括 `WorkspaceId`、`WorkspaceName`、`CreateTime`。需要其他明细字段时以官方资源 schema 为准。
- `WorkspaceId`、`WorkspaceName`、`CreateTime` 是 `Workspaces` 列表项内字段，不是数据源顶层 `Fn::GetAtt` 属性；顶层可用属性只有 `WorkspaceIds` 与 `Workspaces`。
- 在 `AppWorkspaceId` 中引用数据源返回值会形成隐式依赖，查询通常先于应用执行；只有隐式依赖无法表达顺序或业务明确要求时才补充 `DependsOn`。
- 若数据源带 `Condition`，引用其返回值的输出应使用相同条件，避免条件不成立时解析不存在的资源。

## 易错边界

- 数据源不是工作空间创建、修改或删除资源，也不能替代应用创建。
- 把 `WorkspaceIds` 或 `Workspaces` 整包填入 `AppWorkspaceId` 会导致单字符串属性类型不匹配；先取得单个 ID。
- 混用顶层返回属性与 `Workspaces` 列表项内字段是常见引用错误。
- 无必填属性不代表可省略资源声明；仍须声明 `DATASOURCE::MOBI::Workspaces` 后才能引用其输出。
- 创建应用的完整输入取舍见[创建魔笔应用](knowledge://clouds/aliyun/products/mobi/mobi-app-creation.md)。

## 官方来源

- `DATASOURCE::MOBI::Workspaces` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-mobi-workspaces
- `ALIYUN::MOBI::App` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mobi-app
- 魔笔产品指南：https://help.aliyun.com/zh/mobi/
