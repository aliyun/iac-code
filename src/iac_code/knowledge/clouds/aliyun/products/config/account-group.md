# 组建多账号聚合审计账号组（ALIYUN::Config::Aggregator）

返回产品入口：[配置审计（Config）](knowledge://clouds/aliyun/products/config/config.md)。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator>。

## 何时采用

需要把多个成员账号的配置审计数据集中到一个账号组查看和评估时，声明 `ALIYUN::Config::Aggregator`；只评估当前账号时不需要该资源。账号组是账号级长期资源，通常先于业务栈存在，复用与同栈新建的取舍见主入口。以下属性均直接位于该资源的 `Properties` 下。

必填：`AggregatorName`（string，账号组名称）、`Description`（string，账号组描述）。

## 先定成员账号来源（AggregatorType）

`AggregatorType`（string，可选）官方 schema 的 AllowedValues 为 `RD`、`CUSTOM`、`FOLDER`，默认值 `CUSTOM`；选型即选成员来源：

- `RD`（全局账号组）：聚合资源目录内全部账号，此时 `AggregatorAccounts` 可为空（摘录该句截断，完整语义以官方 schema 为准）。依赖账号已加入资源目录，适合企业已用资源目录统一组织成员、希望全量覆盖的场景。
- `FOLDER`（文件夹账号组）：按资源目录文件夹聚合，必须设置 `FolderId`。`FolderId`（string）可指定多个文件夹 ID，用英文逗号分隔；该条件句在离线摘录中被截断，完整条件以官方 schema 为准。
- `CUSTOM`（自定义账号组，服务默认值）：成员账号由 `AggregatorAccounts` 显式指定。

`AggregatorAccounts`（list，可选，完整路径 `Properties.AggregatorAccounts`）声明成员账号。官方属性表已核实列表项的嵌套字段（完整定义见页首官方资源文档）：`AccountId`（Number，必填，成员账号 ID）、`AccountName`（String，必填，成员账号名称）、`AccountType`（String，可选，成员账号归属，仅支持 `ResourceDirectory`，即资源目录）。外层清单与三个嵌套字段均允许更新（见「更新时的保留规则与引用影响」）。注意 `AccountId` 官方类型是 Number 而非 String，按数值语义写入，不要沿用字符串写法；整个清单参数化时用能承载列表的 `Json` 参数。已核实字段之外的层级与取值仍不得按 Config API/SDK 参数名推断，需要时查官方定义。

## 参数化时的命名与类型对应

属性交给调用方参数时，调用方明确指定的参数名、类型与引用写法优先照写。未单独指定名称、按「逻辑 ID 拼接属性原名」约定命名时，属性原名指官方 schema 中 `Properties` 下的字面键名，逐字拼接、不改大小写，不得在逻辑 ID 与属性名之间插入资源短名或产品名：`AggregatorName`、`AggregatorAccounts`、`AggregatorType` 的原名自带 `Aggregator` 前缀，而描述属性的官方原名就是 `Description`，参数名应为 `<逻辑ID>Description`，不是 `<逻辑ID>AggregatorDescription`；`ALIYUN::Config::Rule` 的 `Description` 等同名属性同理。`Parameters` 键与 `Properties` 中 `Ref` 目标必须逐字一致；交付前逐个参数核对拼接结果与引用目标，防止参数定义与引用错位或误用其他资源的输入。

类型按官方属性表对应：`AggregatorName`、`Description`、`AggregatorType`、`FolderId`（string）用 `String` 参数；`AggregatorAccounts`（list）用 `Json` 参数承载，不用 `String` 代替。调用方限定的业务取值写进对应参数的 `AllowedValues`，只写调用方给定的取值，不自行扩成官方 schema 的全量枚举。

参数元数据只按调用方明确要求逐项写入（如要求的 `NoEcho`、`AllowedValues` 及其取值），未要求的 `Description`、`Label` 等说明性元数据不要主动补写，新建与更新同样适用。通用元数据写法见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

必填性用**不设 `Default`** 表达：官方参数语法规定，参数无默认值且创建栈时未传值会直接报错，因此「无默认值的必填参数」只需省略 `Default`，不需要额外标记。`Required` 是参数语法中仅在控制台前端生效的可选属性，不影响参数校验，不是表达必填性的手段；不要因调用方要求「必填」就顺手补写 `Required: true`——未明确要求时与 `Description`、`Label` 同样不写，新建与更新同样适用，`ALIYUN::Config::Rule` 的参数化同理。来源：官方参数语法 <https://help.aliyun.com/zh/ros/user-guide/overview-10>。

## 前提数据与输出

- 成员账号、文件夹等前提数据（账号 ID、文件夹 ID）来自资源目录侧，模板只引用其 ID，由调用方提供并按其要求控制可见性，不在知识库里固化具体账号。
- 输出属性只有 `AggregatorId`（账号组 ID），其他属性名都不能作为 `Fn::GetAtt` 目标。新建账号组后通常输出该 ID 供后续使用。最短局部片段（占位符，逻辑 ID 按实际模板替换）：

```json
{"Fn::GetAtt": ["<账号组逻辑ID>", "AggregatorId"]}
```

- `ALIYUN::Config::Rule` 没有接收账号组 ID 的属性，聚合关系在 Config 服务侧生效；资源独立性与显式顺序的处理见主入口。

## 更新时的保留规则与引用影响

官方属性表的「允许更新」列（<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator>）把账号组属性分成两类，直接决定一次变更是原地改值还是走新建/替换决策：

- **允许原地更新**：`AggregatorName`、`Description`、`AggregatorAccounts`（含嵌套的 `AccountId`、`AccountName`、`AccountType`）。改名、改描述、增减或调整成员账号清单都可走普通栈更新。
- **不允许更新**：`AggregatorType`、`FolderId`。普通更新必须把这两个字段按原模板原样保留既有取值或引用表达式：不得顺手改写或删除，也不得给原本未写的字段补默认值（例如补 `AggregatorType: CUSTOM`；现值等于默认值也不改变原有写法）；原来经参数引用的，保持原引用表达式与参数定义不变。

**最小差异保留规则**：调用方只要求某项变更（如增减成员、更换成员清单的输入来源）时，只改承载该变更的属性或其引用；模板中未请求改动的资源、参数（包括不再被引用但调用方要求保留的旧参数及其 `NoEcho`、`AllowedValues` 等元数据）、输出、条件与逻辑 ID 逐项保持原样——参数名与类型、输出的取值表达式（含 `Fn::GetAtt` 目标）、未涉及资源的 `Properties` 都不动，不删减、不改既有 `Ref`/`Fn::GetAtt` 写法、不调整参数或属性的声明顺序，也不给参数补写 `Description`、`Label`、`Required` 等未要求的元数据。这类「顺手完善」与改值一样属于未请求变更，会破坏对原有配置的保留。更换输入来源时改的是属性内的 `Ref` 目标，不是删参数或改参数名；其余引用表达式与参数定义保持原样，除非调用方明确要求改动。

**确需改类型或换绑资源夹**：二者都不允许更新，不能按普通栈更新直接改。先与调用方确认新建或替换策略（新账号组如何命名与组织、旧组去留、引用如何迁移）再落模板；官方摘录未说明提交此类更新时 ROS/云端的具体行为，不臆断是报错还是自动替换。替换会重建账号组，唯一输出属性 `AggregatorId` 随之改变：本栈经 `Fn::GetAtt`/`Outputs` 暴露的 ID、其他栈的跨栈引用及调用方侧使用旧 ID 的配置都会失效或仍指向旧组，须同步迁移；旧账号组的去留按与调用方确认的策略处理。只改名称、描述或成员清单的原地更新不改变该 ID，下游引用无需变动。

**交付前复核**：对照原始模板逐项核对差异，确认未请求的资源、参数（含元数据与声明顺序）、输出、条件与不允许更新字段（`AggregatorType`、`FolderId`）均未被改动，仅请求变更的字段发生变化；输出仍只引用已核实的 `AggregatorId`，不新增未核实的输出名；发现额外差异先回退再交付。

## 未确认字段查证

`RD` 的完整语义与 `FOLDER` 的完整条件句在离线摘录中截断（`AggregatorAccounts` 列表项结构已按官方属性表核实，见上文）。**仅当本次模板确需依赖这些截断语义时**（如选用 `RD`/`FOLDER` 并要确认其成员或绑定条件）才查官方 schema：用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::Config::Aggregator"})`，再对照上方官方资源定义；仍无法确认就标记未核实，不写入模板。`CUSTOM` 自定义账号组场景所需的属性名、类型、必填性、嵌套成员结构与唯一输出 `AggregatorId` 本页均已核实，直接落模板，不需要先调 schema 接口或联网再确认一遍（查证顺序见主入口）。临时错误的等待、单次重试与停止条件按[创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)的字段查证流程执行。
