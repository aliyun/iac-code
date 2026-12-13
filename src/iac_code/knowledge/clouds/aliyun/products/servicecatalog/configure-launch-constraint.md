# 为产品组合配置启动约束

在阿里云 ROS 模板中使用 `ALIYUN::ServiceCatalog::Constraint`，为指定产品组合中的产品设置启动约束时，采用本专题。资源文档将 `ConstraintType` 固定为 `Launch`，用于把产品在该组合中的启动操作绑定到指定 RAM 角色；本页覆盖该资源的模板编写、更新与排查判断。产品级选型与入口见[服务目录 ServiceCatalog 产品入口](knowledge://clouds/aliyun/products/servicecatalog/servicecatalog.md)。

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

- `ConstraintType` 必填，官方定义固定为 `Launch`；新建模板经参数传入且调用方要求取值限制时，用 `AllowedValues: ["Launch"]` 在输入边界落实该固定值，而不是仅靠部署时人工把关；无论是否写该限制，取值都只能是 `Launch`。更新既有模板时按保留规则维持原参数定义与引用，不顺带增改。
- `Config` 必填，为 map。启动约束的官方格式为 `{"LocalRoleName": "<role_name>"}`；`LocalRoleName` 是 `Properties.Config` 内的嵌套键，不是 `Properties` 的直接子属性。按官方格式填写角色名，使用角色 ID 前先核对目标含义。
- `Config` 经参数传入时，对应参数类型应为 `Json`：它是 map，不是 `String`；官方把 `Json` 定义为“一个JSON格式的字符串”，实参解析结果须是 JSON 对象（如 `{"LocalRoleName": "<角色名>"}`），裸角色名或解析后仍为字符串标量的双重编码取值都不满足 map 定义。参数类型与条件定义规则见 [ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 调用方要求“无默认值的必填参数”时，必填由不设 `Default` 表达：官方语义是未传值且未定义默认值即报错，无需其他元数据“补必填”。`Required` 是可选元数据，仅影响控制台前端展示，不参与参数验证；官方 Constraint 示例对四个必填输入声明 `Required: true`，属于示例写法而非资源 schema 要求，仅在调用方明确要求时添加。参数元数据以调用方明确指定为准：指定的 `NoEcho`、`AllowedValues` 等逐项落实在对应参数定义内；调用方限定仅使用明确指定的字段、不另加元数据时，该限定优先于通用参数元数据规范，不额外添加 `Required`、`Label`、`Description`、`AssociationProperty` 等未请求项。`Default: null` 表示取值为空并跳过校验，不能用来表达必填。参数语法见 [ROS 参数语法](https://www.alibabacloud.com/help/zh/ros/user-guide/overview-10)。更新既有模板时按保留规则维持原有必填表达，不顺带增删 `Required` 或 `Default`。
- `Ref` 绑定按属性语义核对：`Config` 必须引用承载约束配置的参数，常见输入错误是把它误绑到部署开关或条件开关等用途不符的 `String` 参数，不凭参数名相近推断用途。
- 逻辑 ID 判定：调用方以“〈业务名〉对应〈产品〉的〈资源〉”映射句指定资源时，该业务名即资源逻辑 ID，而非仅描述场景；`Resources` 键、参数名前缀与 `Fn::GetAtt` 第一操作数均由它推导，不改用资源类型短名，同前缀的输出名（如“〈业务名〉Result”）可交叉印证。官方示例的逻辑 ID 与“〈类型短名〉的 ID”式返回值描述（指属性名 `ConstraintId`，不是逻辑 ID）都不构成改用类型短名的依据；逻辑 ID 取错会同时引发资源键、参数命名与输出引用三类错误。
- 输入参数问题按层排查，每层对照官方定义核对后再看下一层：先看参数定义（`Config` 对应 `Json`，`ConstraintType`、`PortfolioId`、`ProductId` 对应 `String`，必填输入没有漏建参数，以无 `Default` 表达必填；逻辑 ID 按上条判定，输出名、参数名与绑定逐项按调用方指定落实，不改用自选名称；其余参数按给定命名规则从最终逻辑 ID 推导，擅自改名会连带破坏参数命名与 `Fn::GetAtt` 引用；元数据逐项对照调用方指定，不缺漏也不多加）；再看取值形态与限制（`Config` 实参为 JSON 对象，`ConstraintType` 仅 `Launch`）；然后逐属性核对 `Ref` 绑定与下游输出引用；最后核对是否误用了其他资源的输入，以及是否多写了未被请求的参数字段（如 `Required`、`Label`）。绑定无误不代表取值形态正确，反之亦然。
- `Description` 可选，长度为 1–128 个字符；仅在能帮助识别约束用途时填写。
- 产品、产品组合、RAM 角色的创建，以及产品与组合的关联和授权，不在本资源覆盖范围内；完成后再把对象标识传入模板。

## 更新已有约束：最小差异与既有配置保留

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint)的“允许更新”列把字段分为两类，收到更新请求先据此判断影响：

- 允许更新：`Config`（map，含嵌套的 `LocalRoleName`）与 `Description`。仅修改它们时原地更新生效，约束对象不重建，`ConstraintId` 不变，既有 Outputs 与 `Fn::GetAtt` 引用不受影响，无需改写输出表达式。
- 不允许更新：`ConstraintType`（固定 `Launch`）、`PortfolioId`、`ProductId`，三者均必填。改动任一取值都会触发资源替换，约束对象重建并产生新的 `ConstraintId`，消费旧 ID 的输出与下游引用都需同步更新；此类改动须先向用户说明影响并取得确认，不夹带在仅换角色或改描述的更新里。更新与替换的通用机制见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

用户提交已有模板、仅要求更换启动角色或修改约束描述时，先区分“改参数取值”还是“改模板字段”，再按最小差异处理：

- 先读原模板确认各字段的承载方式。常见的参数化写法是 `Config` 经 `Ref` 绑定到无默认值的 `Json` 参数：此时更换启动角色属于改参数取值，在更新栈时传入新的 `{"LocalRoleName": "<角色名>"}` 即可，模板本身无需任何改动。
- 被改字段经参数承载时只改参数取值：新取值通过更新/部署时的传入值或既有 `Default` 表达；保留参数名、`Type`（`Config` 仍为 `Json`）、`NoEcho`、`AllowedValues`、`Required`、既有默认值状态与 `Ref` 绑定，不新增、删除或改名参数，不把角色名内联回资源属性，不在字面量与参数之间互相改写，也不给原本无默认值的参数补默认值——这些都会破坏原有输入契约。
- 只有被请求的改动落在模板字段上时才修改模板：角色名以字面量写在 `Config` 内时，仅替换嵌套的 `LocalRoleName` 取值；修改描述仅调整 `Description`，原模板没有该属性时也只新增这一个属性；两类请求都不顺带改动另一项。
- `Config` 是 map，更新按属性整体取值提交：给出完整的 map，只替换被请求的嵌套键，其余既有键值与结构逐字保留；漏写原有键等于把它们从更新后的配置中删除。
- `ConstraintType`、`PortfolioId`、`ProductId` 的既有取值逐字保留。若原模板经参数 `Ref` 传入这些字段，保留原参数名、参数定义（含 `Type`、`AllowedValues`、`NoEcho`、`Required` 与既有默认值状态）与引用表达式，不改为固化字面量，也不换用其他资源的输入。“允许更新”按解析后的属性取值判断，不看模板文本是否改动：更新栈时给这些参数传入与更新前不同的值，同样构成不允许更新的改动并触发替换。因此仅换角色或改描述的更新中，这些参数的传入值也要与更新前一致；交付前除比对模板文本外，一并核对拟传入的参数值，确认只有被请求字段对应的取值发生变化。
- 模板中未被请求改动的其他资源、参数、输出与条件一律逐字保留：包括参数的 `Type`、`NoEcho`、`AllowedValues`、`Required`、`Default` 等既有元数据，`Conditions` 定义（含本次未被引用的条件分支），以及资源与输出上的 `Condition` 绑定和 `Fn::GetAtt` 表达式；不重写整份模板，不顺带改名、重排、增删或补齐默认值。
- 交付前对照更新前的原始模板逐段核对 `Parameters`、`Resources`、`Outputs`、`Conditions` 及其余顶层字段的差异：资源逻辑 ID、类型与数量；参数名集合及每个参数的类型与约束；各属性的 `Ref` / `Fn::GetAtt` 表达式；Outputs 的名称与取值表达式；条件定义与 `Condition` 绑定。确认只有被请求字段（或其承载参数的取值）变化，未请求的资源、参数、输出与条件保持原样；若改动会触发替换并使 `ConstraintId` 引用受影响，先与用户确认再交付。

## 输出与易错边界

- `Fn::GetAtt` 合法输出仅 `ConstraintId`，可作为约束标识回传；它不是产品 ID、产品组合 ID 或产品版本 ID。`Config`、`Description` 等输入属性不在返回值之列，需要回传时引用对应输入参数。引用规则见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 最常见的层级错误是把 `LocalRoleName` 直接写到资源 `Properties` 下；它必须嵌套在 `Config` map 内。
- 常见配置错误还包括：把 `ConstraintType` 写成其他取值、把 `PortfolioId` 与 `ProductId` 指向不相关对象，或未核对角色名含义就直接填入角色 ID。
- 与 `ProductVersion` 同栈时逐资源核对输入绑定：`PortfolioId`、`Config` 只属于 `Constraint`，不要把 `ProductVersion` 的 `TemplateUrl`、`TemplateType` 等输入接到本资源；`ProductId` 可被两者共享，但须指向同一产品。
- 创建约束不代表已验证角色权限。启动失败时先检查前置 ID、组合内关联、角色权限与所选产品版本，再检查模板语法。
- 字段约束的核对顺序：本专题已核对的官方约束 → [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint) → ROS `GetResourceType` 返回的 schema。在线文档抓取失败或元数据暂时不可用属于来源可用性问题，可稍后重试同一查询；查询失败不代表字段不存在或资源不受支持，不在模板中推断缺失细节。

## 官方来源

- `ALIYUN::ServiceCatalog::Constraint` 资源 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-constraint
- ROS 参数语法（`Required`、`Default`、`Json` 的语义）：https://www.alibabacloud.com/help/zh/ros/user-guide/overview-10
