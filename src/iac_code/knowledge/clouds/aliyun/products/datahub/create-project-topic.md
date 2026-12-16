# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录形态与容量见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。字段与输出约束取自官方 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)。

## 何时采用

- 链路适配未确认（上游采集端、下游消费或分发目标未核实）：先按[DataHub 项目适用场景与上下游链路适配](knowledge://clouds/aliyun/products/datahub/project-scenario-fit.md)判断，再回到结构性选择。
- 新建一整套流式数据接入：同栈先建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（其他栈或手工创建）继续接入新主题：只声明 Topic，用参数或字面量传入真实项目名，不为“同栈”重建 Project；纳管存量项目或改名称/描述见[项目迁移专题](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
- 只需要项目容器、暂不建主题：单独创建 Project，Project 不依赖 Topic；主题建成后扩容、延长保存期或修正属性属变更，全部 Topic 属性官方标注不允许更新，见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

## 必填字段与取值约束

- `ALIYUN::DATAHUB::Project` 必填 `ProjectName`、`Comment`，官方均标注不允许更新；`ProjectName` 长 3–32，以小写英文字母开头，后续可为数字、大小写英文字母与下划线；`Comment` 长 3–1024 字节。创建前确认地域在官方支持列表内，清单见迁移专题。
- `ALIYUN::DATAHUB::Topic` 必填 `ProjectName`、`TopicName`、`RecordType`、`Comment`。`ProjectName` 必须与目标项目真实名一致并满足项目命名约束；`TopicName` 长 3–64、字母开头、仅字母/数字/下划线，大小写敏感见[主题名称大小写敏感与命名规范化](knowledge://clouds/aliyun/products/datahub/topic-name-case.md)；`RecordType` 仅允许 `TUPLE` 或 `BLOB`。Topic `Comment` 必填、长 3–1024 个字符；Project `Comment` 按字节、Topic 按字符，不要互相套用，中文等多字节描述在 Project 侧按字节核算；参数层长度校验的计数单位未被资料覆盖，需精确收敛时先查官方参数规范与资源定义。
- `RecordSchema` 的有无由 `RecordType` 决定：`TUPLE` 必须提供，`BLOB` 不传；写法边界见记录类型专题。不要跨资源套用同名属性与输入：`ProjectName` 在 Project 中是新建项目自身名称，在 Topic 中是归属项目名；Project 输入只有 `ProjectName`、`Comment`，`TopicName`、`RecordType`、`RecordSchema`、`Lifecycle`、`ShardCount` 属 Topic，写进 Project 即为误用另一资源的输入。
- 每个资源显式写出 `Properties`，必填属性不得省略；约束作用于属性最终取值，字面量或 `Ref` 引用同样生效。参数层校验只能对齐官方已核实约束，不得收窄字符集或放宽长度。参数类型与属性类型对齐：String 属性用 String，整数属性（`ShardCount`、`Lifecycle`）用 Number，对象/列表用 Json。业务属性只绑业务参数，误绑开关类参数会把开关取值写入描述等业务字段。

## 项目来源与依赖

- 资源逻辑 ID 以调用方明确绑定为准：“<标识> 对应 <产品> 的 <资源>”里，“对应”前的主语才是 `Resources` 下的逻辑 ID，“产品的”之后的资源名只与产品确定 `Type`。误读绑定会使参数前缀与 `Fn::GetAtt` 目标级联出错；主语也不是输出名，官方 Outputs 语法无跨栈导出字段（[Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 复用已有项目：Topic 的 `ProjectName` 填符合约束的字面量或 String 参数引用（如 `{"Ref": "<参数名>"}`），填的是项目名称值而非 Project 逻辑 ID；取值须与目标项目一致，拼写或默认值漂移会创建失败或挂错项目。同栈创建时，Topic 的 `ProjectName` 引用 Project 的可用输出即建立隐式依赖，ROS 先创建被引用的 Project。最短局部片段（占位符）：

```json
"ProjectName": {"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}
```

- 无属性引用但需保证创建顺序时，在 Topic 上显式声明 `"DependsOn": "<Project逻辑ID>"`；`DependsOn` 只控制创建顺序，不表达项目归属。输出经 `Fn::GetAtt` 读取，边界见下方「传参与输出」。`Ref` 可引用已声明资源、参数或支持的 ROS 伪参数；`Fn::GetAtt` 不能把参数或伪参数当作被取属性的资源，两者目标集合不得混用。这两类资源经 `Ref` 引用的返回值未被现有证据覆盖，需要时查官方 schema，不猜测。
- 资源与输出可挂 `Condition`；调用方要求“仅在条件成立时启用资源与输出”时两者挂同一 `Condition`，条件函数与操作数顺序按调用方指定书写，即使等价写法也合法，细节见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `Label`、`Description`、`Console.` 前缀等展示元数据仅在调用方明确要求或允许时补充；“仅用指定字段/不另加元数据”覆盖参数与输出的 `Description`/`Label`，不只指资源级 `Metadata`，不得以“无害”或猜测为由加字段。

## 传参与输出

参数化 Topic 时，调用方常只对部分输入显式指定参数名或绑定。先区分两类名称：属性名以官方资源定义为准，参数名只是模板输入标识，名称相似不构成绑定；再按下方规则补齐。

- **绑定优先与默认命名**：逐个资源建立“属性 → 输入来源”映射。调用方显式指定的逻辑 ID、参数名或属性绑定优先：已绑定属性用指定参数，字面量属性不生成参数，仅其余未绑定且需外部输入的属性按“逻辑 ID + 属性原名”默认命名。同一属性用途只保留一个输入来源；发现调用方已绑定却仍生成同用途默认参数时，删默认参数、保留显式绑定，不改调用方参数名。逻辑 ID 取调用方明确绑定值，`Ref`/`Fn::GetAtt`/`DependsOn` 用同一值。
- **单一取值分流**：仅当调用方明确固定值、要求字面量或禁设参数时才写字面量；调用方同时要求“外部输入逐项无默认”与“指定取值限制用 `AllowedValues`”时，该属性按未绑定输入处理——按默认命名生成无 `Default` 参数，`AllowedValues` 按给定顺序写官方枚举子集，属性用 `Ref` 引用，不因子集只剩一个值而折叠成字面量，也不为显式绑定重复生成默认参数。官方枚举子集不改变 `TUPLE`/`BLOB` 原始枚举。
- **逐资源回读**：逐个核对每个参数服务的属性、每个必填/条件属性输入来源的唯一性与下游引用；不把一个资源的绑定误用于另一资源；调用方显式让同一参数服务多个属性时仅按声明复用，不自行合并。
- **参数声明条件**：满足官方必填与记录形态条件（清单见上节）。`TUPLE` 时声明并绑定 `RecordSchema`，`BLOB` 时不传也不生成默认参数；`ShardCount`、`Lifecycle` 仅在业务要求时声明，不补默认值或提升为必填。
- **输出引用边界**：先核对逻辑 ID 已在栈内声明且 `Type` 匹配，再取该类型官方返回属性——Project 仅 `ProjectName`；Topic 仅 `ProjectName`、`TopicName`，需要主题名用 `{"Fn::GetAtt": ["<Topic逻辑ID>", "TopicName"]}`。输出名只是 Outputs 标识，不是返回属性；不得把输入属性、Topic ID、逻辑 ID、其他资源名、`Ref` 资源自身或输入参数回显当作返回值，同值亦不可。该白名单只适用这两类创建型资源；只读查询类类型的返回属性未核实，另查官方资源目录。同栈创建时可引用 Project 的 `ProjectName` 传值；复用已有项目且未声明 Project 时，不得引用其逻辑 ID 或输出，需要项目名可用 Topic 的 `ProjectName`。
- 必填参数以不设置 `Default` 表达，用户未传值时由 ROS 报错拦截。官方参数语法的 `Required` 字段仅影响控制台展示、不参与验证（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；调用方未要求时不添加 `Required: true`，也不把该字段当校验手段。
- 名称类参数校验不得窄于官方字符集：`ProjectName` 可用 `^[a-z][A-Za-z0-9_]{2,31}$`，把字符集收窄成仅小写会拒绝合法存量项目名；`TopicName` 可用 `^[A-Za-z][A-Za-z0-9_]{2,63}$`，均配合 `MinLength`/`MaxLength`。Topic `Comment` 参数长度按官方字符数约束对齐；`RecordType` 参数仅在调用方要求参数化或限定取值时生成，`AllowedValues` 按给定顺序写官方枚举子集。存量项目名被误判的迁移后果见项目迁移专题。
- `AssociationProperty` 只用已确认取值，需确认或调用方要求参数元数据时查[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；名称、描述类自由文本参数无已确认项时不臆造，无法确认则省略并如实说明。

### 逐项核对与反例

复核顺序：逻辑 ID → 属性名 → 参数名/绑定 → 参数条件与取值限制 → 输出资源、输出名与返回属性 → 条件与字段范围；任一步不满足先修复，重复默认参数或臆造返回值先修正“属性 → 参数/输出”映射。反例（均为错误写法）：

- 已显式绑定 `Comment` 到 `DescInput` 又生成 `<主题逻辑ID>Comment` 默认参数；参数化任务把“只允许某官方枚举值”折叠成字面量，漏掉无默认参数与 `AllowedValues`；反向，明确固定字面量时又生成多余参数；
- `BLOB` 主题声明 `RecordSchema` 参数，或 `TUPLE` 主题漏声明并绑定；
- 输出取 `Comment`、`RecordType` 等非返回属性，写成 `Name`、`Topic` 等臆造名而非官方 `TopicName`，或改用 `{"Ref": "<主题逻辑ID>"}`、回显输入参数替代返回值；把输出名当作返回属性；
- 复用已有项目时输出 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}`，而栈内未声明该资源；
- 把创建型 Topic 的返回属性套用到只读查询类类型，或反向套用；
- 向 Project 写 `RecordType` 等 Topic 输入，或把 Topic 的归属项目参数误绑到 Project 自身命名。

## 官方 schema 核对

- 本页已核实字段可直接使用；未覆盖、存疑、疑似版本差异或需完整 schema 时，查 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)，不要用 API/SDK 参数名或记忆值替代。摘录只给出部分取值时按常见示例理解，不写成完整枚举或校验白名单；官方 schema 与本页冲突时以当前官方 schema 为准并同步修正。

## 易错边界

- Topic 的 `ProjectName` 拼写与真实项目不一致、不满足命名约束，或误把逻辑 ID 当项目名，会创建失败或挂错项目；同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 混淆 Project `Comment`（字节）与 Topic `Comment`（字符），或把 `Ref` 与 `Fn::GetAtt` 目标集合混用，会把错误约束带入模板；条件资源与输出条件不一致，可能在资源未创建时解析输出。
- 参数或输出校验失败的典型原因与错误写法，见「传参与输出」；离线结构与字段校验不等于云端部署验证，权限、库存、实际创建结果和运行时健康须另行确认。
