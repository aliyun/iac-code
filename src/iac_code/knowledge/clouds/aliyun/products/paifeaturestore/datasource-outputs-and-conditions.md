# 读取数据源返回值与按条件创建

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

需要在栈输出中暴露数据源标识、名称或连接信息，把返回的连接配置复用到另一数据源或下游输入，同一模板在不同环境或用途下选择性创建数据源、为多条件分支取名，或排查条件化 `ALIYUN::PaiFeatureStore::Datasource` 未创建与部署失败时，按本页处理返回值、条件与命名；数据源在所有环境都必建且无需输出时，只需满足[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)中的属性约束。

## 返回值边界（Fn::GetAtt）

官方可用返回属性：`Config`、`CreateTime`、`DatasourceId`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId`（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。需求用中文或业务名描述返回字段时，先映射到上述官方属性名再写 `Fn::GetAtt`，不要按字面造属性名或用输入参数名代替返回属性。

- `DatasourceId`、`CreateTime` 仅在创建后生成，只能作输出，不能写入 `Properties`；获取创建后的数据源 ID 用 `DatasourceId`。
- `InstanceId` 只是输入属性，不在返回属性列表内，不能用 `Fn::GetAtt` 获取。
- `Config`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId` 既是输入也是输出属性：输入来自参数或上游，输出经 `Fn::GetAtt` 读取创建后的值，二者不要混淆；`Config` 输入与返回形态不同，复用前按下节核对。
- 上述清单只对应创建型 `ALIYUN::PaiFeatureStore::Datasource`。改用只读查询类资源时，可用返回属性由其官方定义决定，须另行核实，不能套用本清单；离线材料未提供本产品查询类资源的定义。
- `Fn::GetAtt` 的属性名必须来自上述列表，第一个元素必须是已声明资源的逻辑 ID；`Ref` 用于引用已声明资源、参数或支持的 ROS 伪参数，两者合法目标集合不同，不能混用。
- 输出 `Config` 可能回显连接配置，含凭据时按需选择输出字段，处理方式见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。

获取创建后数据源 ID 的最短片段：`{"Fn::GetAtt": ["<资源逻辑ID>", "DatasourceId"]}`。

## 复用返回的连接配置（Config）

按条件创建数据源后，要把返回的连接配置接给另一数据源或下游输入时，先分清形态。官方把输入 `Config` 定义为 `Map`（非必填、允许更新），把返回 `Config` 描述为“资源配置信息，字符串格式为 JSON”（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。两者同名但表示形态不同：输入是结构化配置，返回是 JSON 字符串。**不能因为同名就默认把返回值原样绑定到另一个 `Map` 输入**；官方摘录也未说明返回值与输入是否逐字一致，不要当作无损回显。

复用前逐项核实：

1. **来源形态。** 区分 `Fn::GetAtt` 读回的 JSON 字符串与上游原始结构化输入（同一个 `Json` 参数或上游 `Map` 值）；源数据源按条件创建时，条件为假的分支没有返回值，不能当作可用来源。
2. **接收端类型。** 查目标资源官方定义或 `GetResourceType`，确认接收结构化对象还是字符串；本产品 `Config` 输入为 `Map`，“字符串形式为 JSON”只是内容表述，不改变声明类型，也不能据此认定返回 JSON 字符串可原样绑定（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。外部参数按传入形态选 `Json` 或 `String`（据[ROS `Parameters` 官方语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要把参数类型与资源返回属性混为一谈。
3. **转换写法。** 形态不一致时，先查 ROS 官方内建函数资料确认受支持写法（通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，查询入口见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)）。离线材料未给出可用转换函数，不要臆造函数名，也不要断言云端可直传。
4. **引用方式与条件一致性。** 源数据源条件化时，复用其返回值的资源或输出必须覆盖条件为假的分支：沿用同一 `Condition`，或改用不依赖该返回值的输入；否则条件不成立时会引用不存在的资源。
5. **配置是否适用于目标。** 官方摘录未展开 `Config` 内部键值；跨数据源复用前按目标 `Type` 与官方定义核实键值与取值，不推断缺失键名。返回 `Config` 可能回显凭据，复用与输出都按[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)的凭据处理规则。

**转换未获证据时的取舍**：核实不到受支持的转换写法时，不要把返回的 JSON 字符串赌作可直传的 `Map` 值；优先按第 1 项复用上游原始结构化输入（多个数据源共用同一份配置时尤其如此），或把该配置作为独立结构化输入重新提供，省去字符串与结构形态之间的往返。仍须确认该配置适用于目标引擎类型与目标属性类型，并在交付中说明未核实的转换与直传行为。`Config` 内部键值、可用转换函数与云端直传结果均未获证据，核实前不写成既定行为。

## 按环境条件创建

`Resources` 与 `Outputs` 的 `Condition` 为 true 时才创建资源和输出信息（据[Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与[Outputs 官方文档](https://help.aliyun.com/zh/ros/user-guide/outputs)）。用 `Conditions` 控制本资源是否创建：以 `Fn::Equals` 比较环境参数（`Ref`）与目标环境值得到条件名，资源声明 `Condition` 指向该条件。引用条件化资源的输出必须声明与资源相同的 `Condition`，否则条件不成立时输出会引用不存在的资源。局部片段（仅示意输出侧写法）：

```json
"DatasourceWorkspaceId": {
  "Condition": "CreateDatasource",
  "Value": {"Fn::GetAtt": ["FeatureDatasource", "WorkspaceId"]}
}
```

其中 `CreateDatasource` 是已声明的条件名，`FeatureDatasource` 是已声明资源的逻辑 ID。条件部署与函数的通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 多条件分支的名称决策

按环境或用途用多个 `Condition` 分别注册 `ALIYUN::PaiFeatureStore::Datasource`、拟共用 `DatasourceName` 或拼接环境、引擎标识时，每个可能成立的分支名称都要独立满足官方约束：以字母或数字开头，仅含字母、数字和下划线，不超过 63 个字符（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。

- **先列清单，再逐分支核算。** 将可能成立的条件名、资源逻辑 ID、名称表达式与是否可能并存列成对照；逐行核对首字符、字符集、长度。条件为假只代表本次不创建，不等于名称已合规；互斥分支也逐项核算。拼接前先限定标识字符集、保证拼接后首字符不是下划线，不要默认连字符、点号会被转换；再按最长组合预留 63 字符预算。
- **同名先核实，不赌平台行为。** 多个条件可能同时成立时，官方摘录未说明同一 `InstanceId` 与 `WorkspaceId` 下 `DatasourceName` 是否唯一，也未说明同名重复注册会自动去重、报错还是后建覆盖先建。拟共用名称时先按[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)核实；未核实前不把同名视为安全，并存分支更稳妥是逐分支取不同名称，或确保条件严格互斥。
- **改名不替代新建。** `DatasourceName` 允许更新；`InstanceId`、`Type`、`WorkspaceId` 不允许更新，因这三者变化需要新数据源时不能靠改名原地切换，见[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。
- **交付核算。** 在逐分支名称清单上给出字符与长度核算结果，说明互斥或并存时的取名处理，并标出未核实项与未执行的云端校验。

## 条件化数据源缺失或创建失败的排查顺序

多环境模板在栈操作后发现数据源不存在或部署失败时，先按下表归类，再进入对应检查项；归类前不要直接修改 `Uri` 或 `Config`。

| 判定依据 | 归类 | 首要处理 |
| --- | --- | --- |
| 本次栈操作实际参数值使资源 `Condition` 为 false，数据源不存在 | 预期跳过 | 确认业务意图；确需创建时修正参数取值或条件定义后做受控更新 |
| 输出漏写 `Condition`、使用另一个条件名或绑定相反条件 | 引用侧条件不一致 | 修正输出 `Condition`，使其与资源声明一致；不要把资源改成无条件创建来掩盖跳过意图 |
| 资源条件为 true 但创建或更新失败 | 属性约束或更新边界问题 | 按下方约束逐项核对；涉及不可更新字段时规划新建 |

1. **先核对条件实际结果。** 找到资源 `Condition` 指向的原始条件定义，取本次栈操作实际的环境参数值，与 `Fn::Equals` 的比较值逐项核对拼写、大小写与取值是否严格一致（`Fn::Equals` 比较两个任意类型的值，见[官方函数文档](https://help.aliyun.com/zh/ros/user-guide/function-equals)）。比较结果不相等时条件为 false，数据源不创建是模板选择的结果，不是注册失败。
2. **再核对引用侧条件。** 引用该资源的每个输出必须声明与资源相同的 `Condition`；漏写或写错时故障在输出引用侧，先修输出条件，再判断资源是否仍需创建。
3. **条件成立后再核对属性约束。** 此时的失败才属于创建路径问题，按[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)逐项核对：`DatasourceName`、`InstanceId`、`Type`、`Uri`、`WorkspaceId` 五项必填；名称、长度与引擎枚举约束见上文及[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)，`Config` 是可选 `Map`，不能用来补必填。字段核对仍通过而失败持续时，再查栈事件、部署日志、权限与上游实例、工作空间、引擎的可访问性，不要反复修改 `Uri` 或 `Config`。
4. **更新失败先分清更新边界。** 失败涉及 `InstanceId`、`Type` 或 `WorkspaceId` 变化时，官方属性表标记这三项不允许更新，应按新实例、引擎或工作空间规划新建数据源，不能靠改 `Config` 或期望原地改动生效，详见[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。

## 容易踩的坑

- 输出与资源用了不同的 `Condition`，或输出漏写 `Condition`，条件不成立的部署会失败。
- 条件化资源在条件成立路径上缺必填属性：条件只控制是否创建，不豁免属性约束。
- 把条件为假的预期未创建误判为注册失败，直接修改 `Uri` 或 `Config`；二者不改变条件，也不会让资源被创建。
- `Fn::GetAtt` 使用清单外的属性名，或把参数名当作取属性的资源目标；把仅输出的属性写入 `Properties` 同样不合法。
- 把返回的 `Config`（JSON 字符串）当作 `Map` 输入原样直传给另一个数据源或下游结构化参数，未核对目标类型与所需转换。
- 假定返回 `Config` 与输入逐字一致、内部键值已知，就直接复用到另一引擎类型的数据源。
- 只核对当前成立分支的名称，或拼接出连字符、点号、下划线开头、超长名称；并存分支默认同名会被自动去重或后建覆盖先建。
