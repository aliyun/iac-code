# SAE 命名空间参数绑定与输出引用核对

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，与[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)、[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)互为补充。

## 何时采用

模板通过参数把命名空间标识（完整 `NamespaceId` 或短版 `NameSpaceShortId`）传入 `ALIYUN::SAE::Namespace`（创建）或 `DATASOURCE::SAE::Namespace`（只读查询），并把结果引用给下游资源或输出时；以及模板校验、建栈出现参数约束不满足、属性拼写错误或输出引用不匹配，需要逐项复核时。

## 参数名与属性名是两个命名域

- `Parameters` 下的参数名由调用方自定，只是取值的标签；`Properties` 的键和 `Fn::GetAtt` 的属性名由资源定义固定，不能随参数名改写，也不能把参数名当属性名使用。
- 绑定方向：资源属性 ← `{"Ref": "<参数名>"}`；下游取值 ← `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性名>"]}`。`Ref` 的目标是参数名（或伪参数），`Fn::GetAtt` 的第二元是目标资源官方输出列表中的属性名，两者不可互换。
- 固定拼写最易错的是数据源短版 ID 属性与输出 `NameSpaceShortId`（S 大写）；`NamespaceId`、`NamespaceName` 的 s 小写。上述拼写已逐字对照[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)核实，使用时直接照抄，不要自行“纠正”拼写。参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 官方完整 ID 格式 `regionId:logicalId` 中的 `logicalId` 指命名空间标识的短段（[创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)），与模板 `Resources` 的逻辑 ID、参数名无关；不要因名称相似把模板逻辑 ID 填进该段，也不要把模板命名习惯当作该段的取值规则。

## 参数声明字段与必填性表达

- 参数定义字段只使用官方 Parameters 语法支持的字段（如 `Type`、`Default`、`AllowedValues`、`AllowedPattern`、`MaxLength`、`MinLength`、`NoEcho`、`Description`、`Label`、`ConstraintDescription`、`AssociationProperty`，完整清单见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要自造官方语法之外的字段。
- 必填性由**不设置 `Default`** 表达：调用方未传值且无默认值时 ROS 报错，因此无默认值的参数在建栈时必须由调用方供值。`Required` 字段仅影响控制台前端展示，官方语法明确「仅在前端体现效果，并不影响参数的验证」；不要用 `Required: true` 代替“无默认值”表达必填。
- **属性可选、默认值与输入必填分开看**：资源属性可选或带默认，只说明资源本身不强制该属性、未显式传值时可取默认；调用方要求某个输入由外部传值时，仍要为该输入建一个不设置 `Default` 的参数并绑定，要求沿用默认则直接省略属性。不要给数据源硬加“必填属性”。属性是否必填看资源定义，参数是否必须由调用方供值看有无 `Default`，两者分别核对。
- **约束字段是否显式写入**：先确定约束归属的输入，再决定是否写成参数级校验字段——调用方明确指定取值限制或要求建栈前拦截非法值时，用 `AllowedValues`、`AllowedPattern`、`MaxLength` 落在该参数上；调用方要求最小参数声明或未指定取值限制时，不附加未被要求的校验或展示字段；资源 schema 的枚举（如 `RefreshOptions` 的 `Always`/`Never`）约束的是属性取值，不是调用方指定的参数限制，不能据此补写 `AllowedValues`，官方属性约束仍是取值边界。「明确指定」指针对该输入给出的具体枚举、字符模式或长度界限；条件式通用写法约定本身不是限制。
- `Description`、`Label` 等是说明性或前端展示元数据，不参与取值校验；取值约束必须落在 `MaxLength`、`AllowedPattern`、`AllowedValues` 等约束字段，并以所绑定属性的官方约束为准，描述里的格式提示不等于已生效的校验。调用方未要求元数据时保持参数声明最小，不要自行附加描述或展示字段。
- 参数级校验与资源支持范围分开核对：是否写校验字段属调用方要求层面的判断（`NoEcho` 只遮蔽回显、不是取值限制）；参数 `AllowedValues` 不扩大资源页当前支持用途，指定值超出支持范围时标记需官方确认、不宣称可部署；schema 摘要比资源页更宽或截断时，不把宽枚举/宽模式当作可部署白名单。Secret 的类型、名称与数据格式约束见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)；刷新策略的取值语义与生效条件见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，此处不重复。

## 约束落点：按输入语义判断，不按“是 ID 参数”判断

约束只加在实际承载该取值的输入上（依据[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)与[创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)）：

- 绑定到数据源 `NameSpaceShortId` 的输入：不超过 20 个字符、仅小写英文字母和数字、不带地域前缀；可在参数上用 `MaxLength: 20` 与限定小写字母数字的 `AllowedPattern` 落实。
- 绑定到完整 `NamespaceId`（创建属性或数据源查询属性）的输入：**不适用**短版 ID 的 20 字符与小写字母数字限制。格式为 `regionId:logicalId` 或 `logicalId`（常见示例，完整规则以官方定义为准）；带地域前缀时应与资源栈地域一致，写法与更新行为见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。创建资源 logicalId 段官方仅明确字符集（小写英文字母或数字），长度上限未见官方声明，不外推数据源的 20 字符限制；未列出的约束按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核实。
- 必填性也按资源归属：创建资源的 `NamespaceId` 必填且不允许更新，`NamespaceName` 必填；数据源三个查询属性均可选。不要把创建资源的必填性套到数据源输入，也不要因数据源可选而放松创建输入。
- 参数类型与所绑定属性的类型一致：上述标识属性均为 String，对应参数用 `String`；Map/对象或列表属性用 `Json`，整数用 `Number`，可用类型以 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10) 为准。每个输入只属于它对应的资源属性：完整 ID 参数绑定 `NamespaceId`，短版 ID 参数绑定 `NameSpaceShortId`，不要互换，也不要把另一个资源的输入参数误用到本资源。

## 显式绑定优先，其余输入才用默认命名

- 调用方已显式指定绑定的输入（指定参数、固定值或引用表达式），按原样使用该绑定，不再为它另设参数或改名。
- **属性名出现 ≠ 参数名已指定**：调用方在需求中列出要传入的属性名（如 `NamespaceId`、`NameSpaceShortId`）时，指明的是要绑定的资源属性；除非同时显式给出参数名或绑定表达式，该输入仍属未单独指定，参数名按调用方的默认命名约定补齐。不要仅因属性名出现在需求中就直接以属性原名作参数名；参数名恰与属性名相同也不构成显式指定的证据。
- 仅对未被显式指定的其余输入按默认命名补齐参数；同一输入只对应一个来源，已显式绑定的输入不得再生成重复的默认参数。
- 核对方法：正向遍历各资源 `Properties`，确认每个输入恰有一个来源；反向遍历 `Parameters`，确认每个参数确实被资源、条件或输出引用，没有与显式绑定重复的冗余参数。

## 输出引用边界

- `ALIYUN::SAE::Namespace` 的 `Fn::GetAtt` 输出仅 `NamespaceId`；`Ref` 返回值现有证据未覆盖，使用前按[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)的提示核实。
- `VpcId`、`VSwitchId`、`AppCount`、`LastChangeOrderStatus` 等详情只属于数据源的输出列表（完整列表见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）。两类输出不得混用：对创建资源引用详情属性，或把数据源输出名当创建属性写入，都会导致校验或建栈失败。
- 输出需要资源返回的详情值时，读取数据源对应的输出属性；不要用输入参数的值替代资源返回值，也不要期望直接引用资源本身就能得到详情。
- 调用方以业务语义（网络、应用个数、发布单状态等）描述要读取的返回值时，先在数据源官方输出列表内按语义定位属性名，再写 `Fn::GetAtt`；列表外的属性不臆造，也不改用输入参数或 `Ref` 资源本身。
- 下游需要详情而栈内只有创建资源时，追加数据源并按[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)的「同栈创建后查询的接线」取值，而不是改引用创建资源的属性。
- 其他 SAE 资源按各自的官方输出列表核对，不要把命名空间的输出规则套过去：`ALIYUN::SAE::Secret` 的输出与绑定排查见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。

## 逐项核对清单

1. 参数声明：逐个参数确认它绑定的目标输入；定义字段均在官方语法支持范围内，必填输入不设置 `Default`，未用不参与校验的字段表达必填，无调用方未要求的元数据或校验字段；长度、字符、枚举等限制落在正确输入上，短版 ID 约束没有加到完整 ID 参数。
2. 绑定唯一：显式绑定的输入没有重复的默认参数；默认命名参数与其余输入一一对应，无冗余；逐个参数核对名字来源——调用方显式指定的照用，其余按调用方默认命名约定，不因需求中出现属性名而改用属性原名。
3. 引用表达式：每个 `Ref` 的目标存在于 `Parameters`（或为伪参数）；每个 `Fn::GetAtt` 逐一确认逻辑 ID 对应的资源类型，且属性名在该类型的官方输出列表内——创建资源只能用 `NamespaceId`，详情走数据源；输出值取自资源实际返回的属性，不用输入参数或资源本身替代。
4. 拼写：`NameSpaceShortId` 等固定属性名逐字一致；参数名不必与属性名相同，但属性名不得随参数名改写。
5. 条件与依赖生效：资源与输出受条件控制时，引用方与被引用方的条件绑定一致；同栈先建后查的引用链完整，无直接引用时按需 `DependsOn`（均见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）。

## 易错边界

- 把短版 ID 的 ≤20 字符、仅小写字母数字约束加到完整 `NamespaceId` 参数上，合法完整 ID 反被拒绝。
- 把 `NameSpaceShortId` 写成 `NamespaceShortId`，或把 `NamespaceId` 写成 `NameSpaceId`。
- 为已显式绑定的输入再生成默认参数，造成同一输入双来源或参数冗余。
- 把需求中出现的属性名当作调用方显式指定的参数名，直接以属性原名建参数，偏离调用方对未指定参数的默认命名约定。
- 用 `Required: true` 表达必填：该字段仅影响控制台前端展示、不参与校验，必填性应由不设置 `Default` 表达。
- 对创建资源使用 `VpcId`、`AppCount` 等数据源输出名做 `Fn::GetAtt`。
- 输出写成对输入参数的 `Ref`，而不是读取数据源实际返回的属性。
