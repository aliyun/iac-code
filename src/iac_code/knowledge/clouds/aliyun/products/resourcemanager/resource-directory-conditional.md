# 按条件开通资源目录

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」；角色与资源组查询的条件处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)，管控策略条件创建见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。本页补资源目录的开通选型、无属性边界与条件开通后的输出处置。

## 何时采用：开通目录还是选资源组

- 仅当企业治理环境确需建立多账号组织关系（官方定位为多级资源（账号）关系管理服务，具有全局一致性；把企业多个账号组织到目录结构中，支撑财资、安全、审计与合规集中管控）时，才声明 `ALIYUN::ResourceManager::ResourceDirectory` 开通资源目录；无条件部署同样先核对这条选型边界。资源目录定位见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)。
- 只需在单个阿里云账号内做多地域、多产品的资源分组与授权管理：选资源组，不声明本资源；开通资源目录不提供单账号分组能力。
- 不能把开通声明当成另外两类操作：一是“创建任意业务资源夹或目录层级”——本类型属性为无，官方仅说明开通后自动创建 Root 资源夹；二是“查询既有目录”——本类型执行开通动作，不是只读查询，`Fn::GetAtt` 返回的是开通后的目录事实。需要建业务资源夹或查询既有目录时，先查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中对应资源类型，不在本资源上臆造属性或查询能力。
- 与角色、管控策略、资源组查询的属性级前置关系官方摘录未给出，组合部署时按各自定义核对、不臆造依赖；目录类输出不替代角色 `RoleId`/`Arn`、策略 `PolicyId` 或资源组 ID。

## 无属性边界与开通后果

- 属性：无。即使调用方要求显式给出属性块，也只写 `"Properties": {}`，不因“字段太少”补造文件夹名、账号、过滤条件或开关属性；其他部署模式的条件必选项按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)核对。
- 开通是有账号级后果的治理动作：官方说明开通后系统会创建一个 Root 资源夹，并将当前账号设置为企业管理账号，该企业管理账号具有管理资源目录的所有权限。未开通的账号（含临时测试账号）一旦声明并执行，就会实际发生这两项后果；把本资源当“无属性、无害”的占位声明而无条件部署，正是漏读边界的误用。
- 可用输出（`Fn::GetAtt` 第二元素）：`ResourceDirectoryId`（资源目录 ID）、`MasterAccountName`（企业管理账号名称）、`RootFolderId`（Root 资源夹 ID）、`MasterAccountId`（企业管理账号 ID）。四者语义不可互换：需要 Root 资源夹 ID 用 `RootFolderId`，不用 `ResourceDirectoryId` 充当；账号名称与账号 ID 各取对应字段。不臆造未列出的返回属性；需要资源返回值时经 `Fn::GetAtt` 取实际属性，不直接 `Ref` 资源自身。

依据：[ALIYUN::ResourceManager::ResourceDirectory 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)属性与返回值说明。

## 条件链与语义核对

同一模板服务多环境、调用方用 `String` 环境参数（可用 `AllowedValues` 限定）决定仅在指定环境开通时，逐环节核对，任一不一致可致条件永不成立或启用环境颠倒；`Fn::Equals` 写法与最短常见示例见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」：

1. 调用方实际取值 → `Fn::Equals` 的比较字面量（`Ref` 环境参数）→ 拼写、大小写一致；若调用方指定了 `AllowedValues`，字面量还须在列表内，未指定时不自行添加该字段。
2. 开通资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，不另造同语义条件；调用方要求保留的条件与参数不因排查删除。
3. 名称一致仍须核语义：字面量须对应要求开通资源目录的环境；挂成另一个合法条件会颠倒启用环境；资源与输出各挂不同条件时，先按启用语义判定哪方挂错并修正。
4. 分流：核对一致且条件不成立是预期跳过，进入「下游引用处置」；任一环节不一致属条件配置错误，先修条件语义，不为消错删条件或强行开通。调用方未要求条件时不声明 `Conditions`，按「何时采用」核对选型即可。

开关参数定义同样逐字段核对：名称与 `Type` 按调用方要求；「无默认值的必填参数」用不设 `Default` 表达；取值限制只在调用方指定时写 `AllowedValues`。未被点名的 `Description`、`Label`、`Required`、`NoEcho`、`AssociationProperty` 等参数元数据不自动补写，避免用说明文字或控制台展示字段改变调用方要求的输入契约。写法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

调用方点名的资源逻辑 ID、参数名、输出名与引用表达式逐字保留。调用方用「业务名 对应 `ALIYUN::ResourceManager::ResourceDirectory`」指明交付对象时，业务名就是 `Resources` 下的资源逻辑 ID；类型短名（如 `ResourceDirectory`）只出现在 `Type`，不能替换资源键，也不能替换 `Fn::GetAtt` 第一元素或直接 `Ref` 的目标。改名会连带改坏 `Outputs` 与下游引用，也不会解决属性或返回值错误；点名输出名仍属 `Outputs`。模板结构写法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 下游引用处置：开通输出

被跳过的开通资源，其 `Fn::GetAtt` 输出与直接 `Ref` 引用项须逐项处置，否则栈失败：

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该资源逻辑 ID 的表达式与直接 `Ref` 该资源的位置，覆盖其他资源 Properties 与全部 Outputs（不能只看 Outputs）；逐项记录引用属性（目录 ID、企业管理账号名称/ID、Root 资源夹 ID）、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一处置并记录理由**，不同引用项可不同：
   - **同条件跳过**：引用项只在开通环境才有意义时，携带与资源同名且启用语义正确的 `Condition` 随资源一并跳过；被跳过项自身的下游引用继续追查，避免失败点后移。
   - **外部既有标识**：该环境确需沿用既有目录、Root 资源夹或企业管理账号标识时，由调用方经专用输入参数提供并核实，引用处改为 `{"Ref": "<参数名>"}`；模板可引用不证明存在。`ResourceDirectoryId` 与 `RootFolderId` 语义不同，需要哪种与调用方确认、不得互替，也不挪用资源组 ID、角色 `RoleId`/`Arn` 或策略 `PolicyId`。
   - **随环境切换**：同一引用项需在开通输出与既有标识间切换时，条件函数写法先查[ROS 条件官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与官方定义，不臆造条件切换函数或取值。
   各处置均保留开通资源自身条件，不为消错删条件、强行开通或挪用另一资源的输入/输出。
3. **修正后重扫**：按第 1 步清单逐项确认处置已落地、无遗漏；实际开通、目录事实与输出以栈事件和返回为准，不推断未证实的云端结果。

## 易错边界

- 把“无属性”当“无后果”：未规划的测试账号一旦声明并执行，仍会创建 Root 资源夹并把当前账号设为企业管理账号。
- 把开通声明当单账号分组、创建业务资源夹或查询既有目录：分别改选资源组能力、产品指南对应操作或调用方核实后的既有标识，不在 `Properties` 补造字段。
- 条件链只看名称：环境取值、比较字面量、启用语义或资源与输出条件不一致，都会导致永不开通、误开通或引用失败。
- 开关参数顺手补元数据：`Description`、`Label`、`Required` 等未被点名不写；`AllowedValues` 只按调用方指定的取值限制写入，必填无默认值以不设 `Default` 表达。
- 被跳过目录仍有无条件 `Fn::GetAtt`/`Ref`：四类目录输出逐项同条件跳过或改用调用方提供的已核实标识，并继续追查其下游。
- 标识互替或改名：目录 ID、Root 资源夹 ID、企业管理账号名称/ID 语义不同，也不与角色、策略、资源组标识互用；资源键与 `Fn::GetAtt` 第一元素同用调用方点名逻辑 ID，参数名与输出名逐字保留。

## 排查结论须记录的判断

涉及开通或条件开通的排查结论须覆盖：① 选型边界（多账号组织关系才开通；单账号分组选资源组；开通不是创建业务资源夹/目录层级或查询既有目录）；② 开通后果与无属性边界（空 `Properties`；开通即创建 Root 资源夹并把当前账号设为企业管理账号）；③ 条件链核对（环境取值、比较字面量、条件名、启用语义，开关参数只含调用方点名字段）；④ 全模板引用清单与逐项处置（引用表达式与调用方点名的资源逻辑 ID/输出名一致；四类输出各自的条件状态、处置与理由；输出值经 `Fn::GetAtt` 取实际返回属性，不直接 `Ref` 资源自身）；⑤ 外部既有标识来源（调用方提供并核实，不互替语义、不臆造切换函数）。云端开通结果、既有目录存在性与标识真实性未核实时标「未核实」并保留查询入口，不以模板字段齐备推定云端结果。

依据：[ALIYUN::ResourceManager::ResourceDirectory 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)属性与返回值；条件核对与引用处置方法沿用[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)的已核实规则；条件语法见[ROS 条件官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
