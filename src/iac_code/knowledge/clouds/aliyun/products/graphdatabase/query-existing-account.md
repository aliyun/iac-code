# 查询已有 GDB 账号

## 何时采用

- 复用栈外既有账号：账号已在目标实例上存在，栈只读取信息，不接管其生命周期。
- 读取同栈刚创建的账号详情，供下游资源属性或栈输出使用；创建侧规则见[新建与维护 GDB 账号](knowledge://clouds/aliyun/products/graphdatabase/manage-account.md)。
- 数据源只读，不创建、不修改账号，也不会补齐缺失账号；目标实例或账号不存在时查询失败。

## 依赖与顺序

- 必填输入为 `AccountName` 与 `DbInstanceId`，可选输入为 `RefreshOptions`；三项在官方定义中均允许更新，改查询目标即重新定位账号（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account)）。
- 输入是 `Properties` 下的顶层字符串，无嵌套结构；查询定位只靠 `AccountName` 与 `DbInstanceId`，`AccountType` 不能当作过滤条件。
- 查询栈外账号不需要 `DependsOn`。
- 同栈先创建后查询时，若数据源输入来自参数或字面值、未引用账号资源，需在数据源上显式声明 `DependsOn` 指向账号资源；若输入已通过 `Ref` / `Fn::GetAtt` 引用账号资源或其输出，引用本身形成隐式依赖，可不重复声明。账号资源 `Ref` 返回内容未确认，需要账号名时优先用已确认的 `Fn::GetAtt` 输出。
- 账号创建资源受条件控制时，查询资源与引用它的输出应声明同一 `Condition`，避免条件不满足时出现无效引用；条件语法见[ROS 模板结构与校验](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 刷新策略

- `RefreshOptions` 默认 `Never`：更新栈时不重新读取数据源，账号在栈外被改动也不会反映到输出。
- 需要每次更新栈都同步最新账号信息时，显式写 `Always`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account)）。
- 未要求控制刷新行为时不主动填写该属性；用户明确指定默认值时仍要显式写入，不要为“补默认值”而自行添加。
- 该属性只属于数据源，写到 `ALIYUN::GraphDatabase::Account` 上无效。

## 输出与易错边界

- 可引用输出见产品入口；必须从数据源自身的逻辑 ID 读取，取错逻辑 ID 会读到创建资源的值或导致校验失败。
- `AccountDescription` 在数据源侧只是输出，不能写进其 `Properties`；数据源不提供密码类输出，查已有账号不能取回或重置密码。
- 查询失败先核对实例 ID 与账号名是否存在、是否匹配，而不是改刷新策略。
- `AccountType` 的取值语义与 `Ref` 返回内容未展开；本页未覆盖的字段用 ROS `GetResourceType`（参数 `ResourceType`）或官方资源定义核对。
