# 为产品组合配置启动约束

在阿里云 ROS 模板中使用 `ALIYUN::ServiceCatalog::Constraint`，为指定产品组合中的产品设置启动约束时，采用本专题。资源文档将 `ConstraintType` 固定为 `Launch`，用于把产品在该组合中的启动操作绑定到指定 RAM 角色；本页覆盖该资源的产品能力、更新影响与排查判断。产品级选型与入口见[服务目录 ServiceCatalog 产品入口](knowledge://clouds/aliyun/products/servicecatalog/servicecatalog.md)。

## 何时采用

- 最终用户自身权限不足以执行产品模板，需要以统一 RAM 角色启动产品，或需要按产品组合集中管理启动身份。
- 产品、产品组合、产品与组合的关联关系以及 RAM 角色已经存在；本资源不创建、不修改这些对象。
- 需要发布或更换模板内容时，不使用本资源，改用[创建并发布服务目录产品版本](knowledge://clouds/aliyun/products/servicecatalog/create-product-version.md)。

## 依赖与前置条件

- `PortfolioId` 与 `ProductId` 均必填，共同定位约束对象；两者须指向已存在且相互关联的产品组合和产品。约束按“产品组合 + 产品”成对生效，跨产品组合前逐个确认目标对象，不能默认一个约束覆盖所有组合。
- 复用已有对象时，产品 ID 与产品组合 ID 由调用方作为参数传入；若对象由同一 ROS 栈内其他资源创建，引用其可用 ID 输出并按需要声明依赖，不在模板中固化猜测值。
- `Config.LocalRoleName` 指向的 RAM 角色必须已存在，并被授予所选产品版本模板实际所需的权限。本资源不创建角色，也不修改角色授权；权限不足应在角色侧补齐。
- 复用集中角色便于统一治理，独立角色便于按组合或产品最小化授权；不要用宽泛权限角色规避逐项授权。
- 约束与产品版本没有直接属性依赖。发布新版本后通常无需重建约束，但应复核新模板是否引入原角色不具备的操作。

## 配置判断

- `ConstraintType` 必填，官方定义固定为 `Launch`；无论模板是否参数化，取值都只能是 `Launch`，不要写成其他值。
- `Config` 必填，为 map。启动约束的官方格式为 `{"LocalRoleName": "<role_name>"}`；`LocalRoleName` 是 `Properties.Config` 内的嵌套键，不是 `Properties` 的直接子属性。按官方格式填写角色名，使用角色 ID 前先核对目标含义。
- 若将 `Config` 参数化，参数类型应为 `Json`，实参须是 JSON 对象（如 `{"LocalRoleName": "<角色名>"}`）；裸角色名或解析后仍为字符串标量的双重编码取值都不满足 map 定义。参数语法见 [ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `Description` 可选，长度为 1–128 个字符；仅在能帮助识别约束用途时填写。
- 产品、产品组合、RAM 角色的创建，以及产品与组合的关联和授权，不在本资源覆盖范围内；完成后再把对象标识传入模板。

## 更新已有约束：最小差异与既有配置保留

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint)的“允许更新”列把字段分为两类，收到更新请求先据此判断影响：

- 允许更新：`Config`（map，含嵌套的 `LocalRoleName`）与 `Description`。仅修改它们时原地更新生效，约束对象不重建，`ConstraintId` 不变，既有 Outputs 与 `Fn::GetAtt` 引用不受影响，无需改写输出表达式。
- 不允许更新：`ConstraintType`（固定 `Launch`）、`PortfolioId`、`ProductId`，三者均必填。`ConstraintType` 无其他有效取值。确需更换 `PortfolioId` 或 `ProductId` 时，普通更新不能原地生效，[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认为 `Disabled`，默认不会自动替换。先用更改集核对目标产品与组合的变更，单独规划新建约束，或在确认资源支持替换且接受影响后启用替换更新。若创建或替换后 `ConstraintId` 改变，逐项核对栈输出及使用旧 ID 的下游引用。

用户提交已有模板、仅要求更换启动角色或修改约束描述时，按以下产品边界处理：

- 更换启动角色属于修改 `Config` 的取值。`Config` 是 map，更新按属性整体取值提交：给出完整的 map，只替换被请求的 `LocalRoleName`，其余既有键值与结构逐字保留；漏写原有键等于把它们从更新后的配置中删除。
- 修改描述仅调整 `Description`；原模板没有该属性时也只新增这一个属性。两类请求都不顺带改动另一项。
- `ConstraintType`、`PortfolioId`、`ProductId` 的既有取值逐字保留。若这些字段经参数 `Ref` 传入，“允许更新”仍按更新栈时解析后的属性取值判断：仅换角色或改描述的更新中，这些参数的传入值须与更新前一致，否则会涉及不可原地更新的属性。
- 模板中未被请求改动的其他资源、参数、输出与条件保持原样，不重写整份模板，不顺带改名、重排、增删或补齐默认值。若更改集显示需要替换，交付前单独确认约束重建及 `ConstraintId` 引用的影响。

## 输出与易错边界

- `Fn::GetAtt` 合法输出仅 `ConstraintId`，可作为约束标识回传；它不是产品 ID、产品组合 ID 或产品版本 ID。`Config`、`Description` 等输入属性不在返回值之列，需要回传时引用对应输入参数。引用规则见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 最常见的层级错误是把 `LocalRoleName` 直接写到资源 `Properties` 下；它必须嵌套在 `Config` map 内。
- 常见配置错误还包括：把 `ConstraintType` 写成其他取值、把 `PortfolioId` 与 `ProductId` 指向不相关对象，或未核对角色名含义就直接填入角色 ID。
- 与 `ProductVersion` 同栈时逐资源核对输入绑定：`PortfolioId`、`Config` 只属于 `Constraint`，不要把 `ProductVersion` 的 `TemplateUrl`、`TemplateType` 等输入接到本资源；`ProductId` 可被两者共享，但须指向同一产品。
- 创建约束不代表已验证角色权限。启动失败时先检查前置 ID、组合内关联、角色权限与所选产品版本，再检查模板语法。
- 字段细节以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint)和 ROS `GetResourceType` 返回的 schema 为准；本页只保留会影响设计、配置或排查结论的字段与条件。

## 官方来源

- `ALIYUN::ServiceCatalog::Constraint` 资源 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint
- ROS 参数语法（`Required`、`Default`、`Json` 的语义）：https://www.alibabacloud.com/help/zh/ros/user-guide/overview-10
