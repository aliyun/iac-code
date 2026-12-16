# 为 FeatureStore 实例接入数据源

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

特征平台需要读写 Hologres、GraphCompute、FeatureDB 或 MaxCompute 中的数据时，用 `ALIYUN::PaiFeatureStore::Datasource` 把该引擎注册为 FeatureStore 实例的数据源。注册只建立数据源对象，不创建引擎实例、FeatureStore 实例或 PAI 工作空间；引擎本身（如 Hologres 实例、MaxCompute 项目）须先行存在并可访问。

## 资源依赖：复用已有还是同栈创建

以下依赖均以既有 ID 传入（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）：

- `InstanceId`（必填，string）：已存在的 FeatureStore 实例 ID，可经 `ListInstances` 接口获取。
- `WorkspaceId`（必填，string）：PAI 工作空间 ID，可经 `ListWorkspaces` 接口获取。

**复用已有资源（常见路径）**：两个 ID 由调用方以参数传入，属性值用 `Ref` 引用，模板内只声明数据源本身。适合上游已由控制台或其他栈管理的情况，避免重复创建与生命周期耦合。

外部输入优先遵循调用方指定的参数名与绑定；其余参数的命名、逐属性 `Ref` 和下游返回值复核见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)。

**同栈创建**：离线材料未提供 FeatureStore 实例与 PAI 工作空间本身的 ROS 资源类型。确需在同一模板内声明时，先查 ROS 官方资源目录与 `GetResourceType` 确认资源类型与属性层级（入口见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)），不得凭字段名或 API/SDK 参数推断 ROS 资源类型、属性层级或依赖关系。

`Uri` 指向的引擎资源同样须已存在，且地址与 `Type` 所选引擎对应。

## 配置判断

以下均为 `Properties` 直属属性，约束据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)核实，只列会改变配置或排查结论的项；完整属性定义以官方文档或 `GetResourceType` 为准。

- `DatasourceName`（必填，string）：以字母或数字开头，仅含字母、数字、下划线，长度不超过 63。不能以下划线开头，也不能包含连字符、点号等其他字符。
- `Type`（必填，string）：只能取官方 `AllowedValues` 中的引擎值（清单见[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)），拼写与大小写须完全一致，不是自由字符串。该枚举约束资源属性本身，不要求复制到模板参数；仅当调用方为该输入明确限定取值时才写参数层 `AllowedValues`，层级区分与复核规则见[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)。
- `Uri`（必填，string）：数据源的资源地址，长度不超过 64，且须与 `Type` 所选引擎对应。各类型的具体地址格式离线材料未展开，填写前查官方资源文档，不要按其他引擎的格式类推。
- `Config`（可选，map）：资源配置信息，官方描述其字符串形式为 JSON。官方摘录未给出内部键值的完整结构，需要时按所选引擎查官方定义，不推断缺失键名；是否提供按业务与调用方要求确定，schema 中的可选不覆盖明确要求传入的约束。把创建后返回的 `Config` 复用回本属性时的形态差异与核实项，见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
- 凭据处理：连接配置含密钥时，常见做法是经关闭回显的参数（ROS 参数的 `NoEcho`）或相应的密钥管理机制传入，避免凭据明文出现在模板正文、参数默认值或栈输出。`Config` 同时是可用返回属性，输出它可能回显连接配置，按需选择输出字段，见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 容易踩的坑

- 漏掉任一必填属性，或把 `Type` 写成枚举之外的值（含大小写不一致），模板校验会失败。
- 名称以下划线开头、带连字符或点号，或 `Uri` 超过 64 字符，都属命名与长度约束违规，部署前先按上述规则自查。
- 把数据源注册当成建实例：`InstanceId`、`WorkspaceId` 指向的对象必须已存在；ID 不存在或权限不足通常在部署阶段才暴露，离线结构校验发现不了。
- 输入与输出属性混淆（如把创建后生成的 `DatasourceId` 写进 `Properties`）：返回属性清单与边界见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
