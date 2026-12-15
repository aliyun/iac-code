# 查询并复用已有 OOS 模板

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题对应 `DATASOURCE::OOS::Template`；新建模板见[在 ROS 栈中创建 OOS 运维模板](knowledge://clouds/aliyun/products/oos/create-template.md)。

## 何时采用

- OOS 模板已由控制台、其他栈或调用方创建，本栈只需读取其正文或元数据，或把正文、格式、标签等传给其他资源与栈输出。
- 只读数据源，不创建、不修改、不删除模板，不能用于管理模板生命周期；需要随栈管理时改用创建资源。

## 依赖与输入

以下属性均位于 `Properties` 下，约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)：

- `TemplateName`（string，必填，允许更新）：唯一查询键，可为字面量、`Ref` 引用参数，或 `Fn::GetAtt` 引用同栈创建资源的 `TemplateName` 输出。官方定义未提供按 `TemplateId` 查询的输入；需要其他查询方式先核对官方 schema，不要推断输入属性。
- 查询目标必须在查询时已存在于云端；名称是否存在、权限是否足够无法离线确认。
- `TemplateVersion`（string，可选，允许更新）：格式为 `"v"+数字`，取值范围 v1–v200，不能写裸数字或其他前缀；不填默认查询最新版本。需要结果可复现时固定历史版本，跟随最新内容时省略。

## 操作决策

- **迁移前归属核对**：先用本数据源按同名查询，用 `CreatedBy`、`TemplateId`（必要时 `UpdatedBy`）判断模板是否由本栈/ROS 创建，与栈内创建资源输出的 `TemplateId` 比对最可核对；`IgnoreExisting: True` 不构成接管。归属判定与处置步骤见[创建专题的「把云端已有模板迁入栈管理」](knowledge://clouds/aliyun/products/oos/create-template.md)。
- **栈更新时的刷新策略（`RefreshOptions`，string，可选，允许更新）**：`Never`（默认值）在更新栈时不刷新数据源、保留原查询结果；`Always` 在更新栈时重新查询。模板可能在栈外被修改、需要每次更新取最新内容时用 `Always`；追求稳定引用时保留默认。不要以为数据源会自动跟随栈外修改。
- **返回值**（`Fn::GetAtt` 合法属性，官方定义共列出 14 项，以下即全部，按用途取用）：
  - 标识与正文：`TemplateId`、`Content`（模板正文）、`Hash`（模板内容的 SHA256，可用于内容一致性比对）、`TemplateFormat`（模板格式，官方示例取值 JSON/YAML）。
  - 类型与共享：`TemplateType`（官方示例取值 Automation/State/Package）、`ShareType`（官方示例取值 Public/Private）、`HasTrigger`（是否含有触发器）、`Description`（模板描述）。
  - 归属与审计：`ResourceGroupId`、`Tags`（标签键值，官方描述为 1–20 个键值对）、`CreatedBy`、`UpdatedBy`、`CreatedDate`、`UpdatedDate`。
  - 上述示例取值不是完整枚举，取值定义与嵌套结构（如 `Tags`）以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)为准。

## 输入绑定与输出引用边界

接入调用方参数时先分清「资源属性名」与「调用方指定的参数名」，再决定输出取哪个属性。约束依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)与[官方创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)。

**输入绑定决策**：

- **属性名不等于参数名**：`TemplateName`、`TemplateVersion`、`RefreshOptions` 是 `Properties` 下官方固定的属性名，`Parameters` 下的参数逻辑名由调用方指定，两者可以不同。属性侧写引用表达式（如 `{"Ref": "<调用方参数名>"}`），参数侧只声明类型与调用方要求的取值限制，不要按属性名再另建一份参数。
- **显式绑定优先**：调用方明确给出某输入的参数名或引用表达式（如「用专用参数交付某属性」）才算显式绑定，按该绑定写入，不再为同一输入生成默认命名参数；「显式参数 + 默认参数」两份声明并存时，资源可能读到未被赋值的默认参数，调用方传入的值被闲置。调用方仅提到属性名、要求传入某属性或限定其取值，属于属性级要求，不构成指定参数名，该输入仍走默认命名。
- **先按调用方命名落位对象**：调用方给出的资源逻辑 ID、输出名、条件名逐字写入 `Resources`、`Outputs`、`Conditions` 的对应键，不得按类型名、产品名或本库示例 ID 改名（本库片段的逻辑 ID 仅为示意）；类型短名（如 `Template`）不是逻辑 ID，输出名也不能挪用作资源逻辑 ID，两者属于不同命名空间。
- **默认命名只兜底**：仅对未单独指定参数名的其余输入（含仅被以属性名提及的输入），按调用方给出的默认命名约定补参数；该约定来自调用方，不是 ROS 产品约束。约定要求按逻辑 ID 拼接属性原名时，先落位调用方指定的逻辑 ID 再派生，取该资源在模板中的实际逻辑 ID，不是类型短名或自拟 ID，否则整组默认参数名连带出错。除非约定明确「参数名与属性名相同」，不要把属性原名直接用作参数名。
- **按输入清点参数清单**：参数总数 = 显式绑定参数 + 其余输入的默认命名参数 + 调用方另行要求的控制参数（如条件判断用参数）。逐个输入核对「一个输入、一个参数、一处引用」，排除按属性名重复生成的参数、未被属性或条件引用的多余参数、未在 `Parameters` 声明的 `Ref`。
- **参数类型跟随属性类型**：本数据源三个输入属性官方类型都是 string，用 String 参数承载；`TemplateVersion` 形似数字但类型是 String，不能声明 Number；整数属性用 Number，map 与列表属性（如创建资源的 `Tags`）用 Json。`AllowedValues` 只能在官方允许值范围内收紧；调用方要求覆盖完整枚举时按官方值写全（`RefreshOptions` 仅 `Always`、`Never`），集合不得增删，排列顺序按调用方的排序约定执行——排序来自调用方，不是产品约束。
- **必填以「无默认值」表达**：必填参数的实际约束是不提供 `Default`——创建栈时未传值且无默认值即报错；参数定义中的 `Required` 按[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)仅在前端表单体现效果，不影响参数验证。调用方要求「无默认值的必填参数」时省略 `Default` 即可，不要为表达必填额外添加 `Required`、`Description` 等调用方未要求的前端展示元数据。
- **元数据只落在被指定的参数上**：调用方要求某类参数（如 Json 类型）开启 `NoEcho` 或写入取值限制、描述时，逐个该类参数写入，不外溢到其他参数，也不补齐未要求的字段；字段写法见上条官方参数语法链接。
- **绑定不豁免属性约束**：经 `Ref` 传入的值仍须满足上方「依赖与输入」「操作决策」的必填、格式、范围与允许值约束——`TemplateName` 必须绑定到确定取值（字面量、参数，或创建资源的 `TemplateName` 返回值），`TemplateVersion` 不能传裸数字或超范围值（跟随最新版本就省略该属性），`RefreshOptions` 不接受布尔值或枚举外字符串。调用方显式指定的可选属性，即使取值等于服务默认值也须显式写入 `Properties`；未要求的可选属性不主动补齐。创建资源的输入同理，字段约束见[创建专题](knowledge://clouds/aliyun/products/oos/create-template.md)。

**输出引用边界**：

- **输出只取本类型实际返回的属性**：栈输出与下游 `Fn::GetAtt` 只能取目标资源类型官方返回值列表中的属性——本数据源为上方 14 项（`Content`、`Hash`、`CreatedBy`、`ShareType`、`TemplateId` 等），不含 `TemplateName`、`ExecutionPolicy`；`ALIYUN::OOS::Template` 仅返回 `TemplateId`、`TemplateName`、`ExecutionPolicy`，`Content`、`Tags`、`Hash` 只在数据源侧返回，不得跨类型索取。
- **描述性输出先映射属性名**：调用方用功能描述而非属性名指定输出时（如要模板 ID），先在该资源类型的官方返回值列表中定位属性名（两类资源的模板 ID 都是 `TemplateId`），再写 `Fn::GetAtt` 指向实际承载该值的资源逻辑 ID；列表中没有对应属性时不得臆造，也不得用输入参数顶替。
- **ID 类输出不能用输入替代**：模板 ID 只能由 `Fn::GetAtt` 取 `TemplateId`；名称、版本参数只是查询条件，用输入参数冒充返回值会让输出与云端实际对象脱节。也不要以 `Ref` 资源自身代替指定属性，`Ref` 对资源的返回语义按各资源官方定义核对；`Fn::GetAtt` 的资源名取实际逻辑 ID，不是输出名或类型短名。
- **别把另一资源的输入接过来**：同栈两类资源并存时逐个核对绑定来源——数据源没有 `Content` 输入，创建资源的正文参数不能接到数据源，数据源的名称参数也不是创建资源的正文来源。

**绑定与引用的逐资源核对**（每个 OOS 资源的每个输入与输出各一次）：① 每个输入的 `Ref` 指向调用方指定的参数名或按约定生成的唯一默认参数，无按属性名重复生成的参数，也无裸属性名参数；② `Ref` 与 `Parameters` 声明一一对应，无多余参数，参数定义只含官方语法字段与调用方要求的元数据；③ 绑定值满足必填、格式、范围与允许值约束；④ 每个 `Fn::GetAtt` 的 `[资源, 属性]` 与该资源类型的官方返回值列表匹配；⑤ 输出未被输入参数替代；⑥ 逻辑 ID、输出名、条件名与调用方指定逐字一致，默认参数名由实际逻辑 ID 派生，`Ref`、`Fn::GetAtt`、`DependsOn` 均用实际逻辑 ID，受条件控制的资源与其每个输出都带对应 `Condition`。该核对只覆盖声明与引用，云端是否存在同名模板、权限是否足够由执行环境验证。

## 同栈先创建后查询

同一 ROS 模板中先创建 OOS 模板、再由数据源按名称查询引用时，必须保证模板资源创建完成后再查询：

- **隐式依赖（推荐）**：数据源的 `TemplateName` 通过 `Fn::GetAtt` 取创建资源的 `TemplateName` 返回值，如 `"TemplateName": {"Fn::GetAtt": ["OosTemplate", "TemplateName"]}`，既保证名称一致，又自动形成创建先后依赖，无需重复 `DependsOn`。
- **显式依赖**：`TemplateName` 通过 `Ref` 引用参数或取字面量、未引用创建资源时，必须在数据源资源上写 `DependsOn` 指向模板资源。
- **条件一致**：创建资源受 `Condition` 控制而可能不创建时，引用它的数据源与相关 `Outputs` 用同一条件，避免查询不存在的模板；条件为假时资源不创建、输出不产生。受条件控制资源的每个下游输出都要带该条件，不能只给资源加条件。条件用 `Fn::Equals` 等函数比较参数取值与指定值，调用方指定判断函数与操作数顺序时逐字照写，通用语法见 [ROS Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- **一致性核对点**（创建成功后）：数据源输出的 `TemplateId`、`Content` 应与创建资源输出的 `TemplateId` 及写入的 `Content` 一致，也可比对 `Hash`；名称对照创建资源的 `TemplateName` 输出核对。这是创建成功后的验收标准，不代表云端结果已验证。

## 易错边界

- 跨类型取属性非法：对数据源取 `TemplateName`、对创建资源取 `Content`，都不在各自的返回值列表内（清单见上方「输出引用边界」）。需要输出名称时引用相应参数，或使用创建资源的 `TemplateName` 返回值。
- `Content`、`Tags` 方向相反：在创建资源上是 `Properties` 输入，在数据源上是输出属性，层级与方向不同。
