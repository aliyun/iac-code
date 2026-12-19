# 为 FeatureStore 实例接入数据源

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

特征平台需要读写 Hologres、GraphCompute、FeatureDB 或 MaxCompute 中的数据时，用 `ALIYUN::PaiFeatureStore::Datasource` 把该引擎注册为数据源。注册只建立数据源对象，不创建引擎实例、FeatureStore 实例或 PAI 工作空间；引擎须先行存在并可访问。

本页按“判适用性 → 核对输入 → 定稿绑定与输出 → 离线校验”组织。逐分支的适用结论、上游存在性依据、五项输入来源与所选引擎记录一次，后续绑定与校验复用，不重复查必填项或枚举；未确认项如实标出。

## 适用性门槛：先判注册还是创建上游

完整决策顺序见[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)的四道门槛，本页只回答“能不能用本资源、输入是否齐备”：

- 五项必填齐备且来源明确：可直接注册，按下文「资源依赖」「配置判断」填写，再按「定稿」绑定与校验。
- 只有引擎类型或连接信息（`Uri`、`Config`），上游是否存在未确认：本资源只注册，不能据此一并创建上游；先取 `InstanceId`、`WorkspaceId` 并确认引擎已存在，仍缺则转第 4 步。
- 需要新建 FeatureStore 实例、PAI 工作空间或引擎本身：本资源不覆盖这些对象，转第 4 步查 ROS 资源目录与 `GetResourceType`，不要用数据源字段推断创建能力。

一条需求同时含“创建上游”和“注册数据源”时，拆成两件事分别选资源。条件化模板每个可能成立的分支独立过这道门槛，分支取名与条件一致性见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 资源依赖：复用已有还是同栈创建

以下依赖均以既有 ID 传入（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）：

- `InstanceId`（必填，string）：已存在的 FeatureStore 实例 ID，可经 `ListInstances` 接口获取。
- `WorkspaceId`（必填，string）：PAI 工作空间 ID，可经 `ListWorkspaces` 接口获取。

**复用已有资源（常见路径）**：两个 ID 由调用方以参数传入，属性值用 `Ref` 引用，模板内只声明数据源本身；适合上游已由控制台或其他栈管理的情况，避免重复创建与生命周期耦合。

**同栈创建**：离线材料未提供 FeatureStore 实例与 PAI 工作空间本身的 ROS 资源类型。确需同栈声明时，先查 ROS 官方资源目录与 `GetResourceType` 确认资源类型与属性层级（入口见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)），不得凭字段名或 API/SDK 参数推断资源类型、属性层级或依赖。

`Uri` 指向的引擎资源同样须已存在，且地址与 `Type` 所选引擎对应。

## 配置判断

以下均为 `Properties` 直属属性，约束据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)核实，只列会改变配置或排查结论的项，完整定义以官方文档或 `GetResourceType` 为准。五项必填按 `InstanceId` → `WorkspaceId` → `Type` → `Uri` → `DatasourceName` 核对：缺名称、地址或业务要求的配置时补输入；缺两个 ID 或上游存在性不明时转资源目录。

- `DatasourceName`（必填，string）：以字母或数字开头，仅含字母、数字、下划线，长度不超过 63。不能以下划线开头，也不能包含连字符、点号等其他字符。
- `Type`（必填，string）：只能取官方 `AllowedValues` 中的引擎值（清单见[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)），拼写与大小写须完全一致，不是自由字符串。该枚举约束资源属性本身，不要求复制到模板参数，分层规则见下文定稿第 4 条。
- `Uri`（必填，string）：数据源的资源地址，长度不超过 64，且须与 `Type` 所选引擎对应。固定 `Type` 后只核实该引擎的地址格式与 `Config` 定义，不逐个引擎比对，也不按其他引擎的格式类推；各类型地址格式离线材料未展开，需在模板内自行构造地址或配置键值时查官方资源文档。调用方把 `Uri`、`Config` 整体传入时按类型绑定即可，不必展开内部结构。
- `Config`（可选，map）：资源配置信息，官方描述其字符串形式为 JSON。官方摘录未给出内部键值的完整结构，需要时按所选引擎查官方定义，不推断缺失键名；是否提供按业务与调用方要求确定，schema 中的可选不覆盖明确要求传入的约束。把创建后返回的 `Config` 复用回本属性时的形态差异与核实项，见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
- 凭据处理：连接配置含密钥时，常见做法是经关闭回显的参数（ROS 参数的 `NoEcho`）或相应的密钥管理机制传入，避免凭据明文出现在模板正文、参数默认值或栈输出。`Config` 也是返回属性，输出它可能回显连接配置，按需选择输出字段，见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 接入后可读回的属性（Fn::GetAtt）

官方可用返回属性：`Config`、`CreateTime`、`DatasourceId`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId`（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。写栈输出时从中取值；需求用中文或业务名描述返回字段时先映射到上述官方属性名，不要按字面造属性名或用输入参数名代替返回属性。单属性栈输出（无条件，或与资源用同一 `Condition`）按本清单与下文定稿规则直接写。

- `InstanceId` 只是输入属性，不在返回清单内，不能用 `Fn::GetAtt` 读回。
- `DatasourceId`、`CreateTime` 仅创建后生成，只能作输出，不能写入 `Properties`；获取创建后的数据源 ID 用 `DatasourceId`。
- `Config`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId` 既是输入也是输出；`WorkspaceId` 读回的仍是传入的既有 ID，不表示创建了工作空间。
- 上述清单只对应创建型 `ALIYUN::PaiFeatureStore::Datasource`；改用只读查询类资源时可用返回属性由其官方定义决定，须另行核实，不能套用本清单（离线材料未提供本产品查询类资源的定义）。
- 输入 `Config` 是 `Map`，返回 `Config` 是 JSON 字符串，同名不同形态；复用与输出回显凭据的判断见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 定稿：参数绑定、类型与输出

适用性成立且五项输入齐备后按本节定稿；只有离线未覆盖细节、多资源绑定冲突或云端校验才转[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)。

1. **资源标识与逐属性绑定。** 调用方点名的资源名称保留为 `Resources` 中的逻辑 ID，`Type` 写 `ALIYUN::PaiFeatureStore::Datasource`，不能用类型末段 `Datasource` 替换调用方给出的名称。外部输入优先遵循调用方指定的参数名与绑定；未单独指定的参数按调用方约定命名，约定为“资源逻辑 ID + 属性原名”时，用该资源在 `Resources` 中的实际键拼接 `InstanceId`、`WorkspaceId`、`Type`、`Uri`、`DatasourceName`、`Config`，不自行缩写、添加分隔符或改用类型名。为每个属性建立“属性 → 参数 → `Ref`”对照后逐个核对。
2. **类型映射与默认值。** 按资源 schema 与调用方约束映射：字符串用 `String`，整数用 `Number`，对象及列表用 `Json`；`Config` 是 `Map`，独立结构化输入用 `Json`，只承载资源配置信息，仅控制是否创建的开关值交给 `Conditions` 与资源 `Condition`，不要误绑到 `Config`。外部必填输入省略 `Default`（创建栈时未传值且无 `Default` 会报错）。
3. **`Required` 与参数元数据。** 据[ROS `Parameters` 官方语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，`Required` 仅控制前端是否显示必填，不参与参数验证；“必填/无默认值/必须传入”落实为省略 `Default`，只有调用方明确写出 `Required` 字段名时才添加，不能把这类措辞读成必须写 `Required: true`。调用方要求仅使用指定字段时，除语法必需和明确要求的字段外，不额外添加 `Description`、`Label`、`Required`、未被要求的 `AllowedValues` 等参数级字段或输出元数据。本节规则优先于[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)的默认元数据建议，常规模板不必为 `AssociationProperty`、`Label`、`Required` 等通用默认项重读该页。
4. **`NoEcho` 与 `AllowedValues` 分层。** 含敏感信息或调用方要求关闭回显时设置 `NoEcho`。`Type` 的四个引擎值是资源属性约束（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)），本身不要求复制到参数；仅当调用方为某个输入明确限定可取值，或明确要求把官方枚举作为该参数范围时，才在该参数上写入一致限制。“类型遵循资源定义”“指定的取值限制用 AllowedValues”等措辞不新增参数层取值限制，也不授权把资源属性枚举反推为参数限制或复制到其他参数。
5. **下游输出。** 输出使用本资源支持的 `Fn::GetAtt`，第一个元素为上述 `Resources` 实际键，不能另用类型名；第二个元素须在上文返回清单内，不能用输入参数或 `Ref` 资源自身代替资源返回值。条件化资源的输出声明与资源相同的 `Condition`。交付前把资源键、参数前缀、六个属性的 `Ref` 和每个输出目标放在同一对照中复核。

## 离线校验与回读

- 用 Python（`python3`）的 `json` 模块做离线结构校验，不要假定会话装有 `jq` 等命令行 JSON 工具：模板可解析、资源与参数及输出集合符合要求、必填属性齐全、枚举与长度合规、`Ref` 与 `Fn::GetAtt` 的目标与属性名合法、条件输出与被引用资源使用同一 `Condition`。
- 校验脚本直接从磁盘读取模板并断言即完成回读；调用方要求回读文件时与校验脚本同批并行执行，不额外增加一轮查询或重复输出模板正文。
- 交付自检按调用方明确要求的字段白名单复核参数与输出：只断言语法必需和调用方点名的字段，不把自行添加的 `Required`、`AllowedValues` 等写成“必须存在”的检查项；核对“必填”时断言参数无 `Default`，不要断言存在 `Required`；多出字段先移除再复核。
- 离线校验通过不等于云端语法校验通过，更不代表部署或运行时健康已验证；交付中如实说明完成的校验层级与未确认项。云端校验入口见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)。

## 容易踩的坑

- 漏必填属性、`Type` 超出枚举或大小写不符、名称以下划线开头或带连字符点号、`Uri` 超过 64 字符，都会在校验或部署时失败，先按上文规则自查。
- 把注册当成建实例：两个 ID 指向的对象必须已存在；ID 不存在或权限不足通常在部署阶段才暴露，离线结构校验发现不了。
- 输入与输出属性混淆，如把仅创建后生成的 `DatasourceId` 写进 `Properties`。
