# PAI 特征平台（PAI-FeatureStore）

PAI 特征平台（PAI-FeatureStore）是阿里云机器学习平台 PAI 下的特征平台，统一管理机器学习特征及其底层数据源。在 ROS 中，本产品当前覆盖的资源是 `ALIYUN::PaiFeatureStore::Datasource`：把一个指向底层数据引擎的数据源注册到已有的 FeatureStore 实例，供特征平台读写该引擎中的数据。资源定义、必填项、枚举与返回属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)为准；本页面向原生 ROS JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`）的编写与离线校验，不代表云端部署或运行时状态已验证。

## 核心选型与操作判断

- **先定引擎类型。** `Type` 是受限枚举，官方 `AllowedValues` 为 `Hologres`、`GraphCompute`、`FeatureDB`、`MaxCompute`；`Uri` 必须是所选引擎的资源地址；官方摘录未展开 `Config` 的内部结构，填写前应按所选引擎查官方定义。命名、长度与连接配置的逐项判断见[为 FeatureStore 实例接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。
- **迁移或改配先分清更新边界。** 对已经由目标栈管理的数据源，`DatasourceName`、`Uri`、`Config` 允许随栈更新；`InstanceId`、`Type`、`WorkspaceId` 不允许更新，后三者需要变化时应规划新建数据源并决定旧数据源去留，不能直接改模板期望原地生效。既有对象纳管、原实例与工作空间保护及旧资源清理边界，见[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。
- **默认复用上游，不在本栈建实例。** 本资源只做注册，不创建 FeatureStore 实例、PAI 工作空间或引擎侧资源；`InstanceId` 与 `WorkspaceId` 传入既有 ID，分别经 `ListInstances`、`ListWorkspaces` 获取。确需同栈创建上游时，先确认对应 ROS 资源类型与属性再声明，不得凭字段名或 API/SDK 参数推断。复用与同栈创建的取舍见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。
- **五个必填属性缺一不可。** `DatasourceName`、`InstanceId`、`Type`、`Uri`、`WorkspaceId` 必填；`Config` 在资源 schema 中可选，但业务或调用方要求提供时仍须显式传入，不要为外部必填输入擅自增加默认值。外部输入的参数命名、逐属性绑定、取值限制写在参数层还是属性层及返回值目标，按[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)复核；“必填/无默认值”是取值语义，用省略 `Default` 表达，不要据这类措辞添加 `Required` 字段；条件只控制是否创建，不豁免属性约束。
- **按环境决定是否注册。** 一套模板覆盖多环境时，用 `Conditions` 控制数据源是否创建，引用该资源的输出必须使用同一 `Condition`；所有环境都必建时不需要条件。栈操作后发现数据源不存在或部署失败时，先核对环境参数实际值与条件比较值，区分条件为假的预期跳过、引用条件不一致与条件成立后的属性违规，不要先改 `Uri` 或 `Config`；返回属性、输入/输出边界与排查顺序见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
- **返回的连接配置不能默认原样复用。** 输入 `Config` 是 `Map`，`Fn::GetAtt` 返回的 `Config` 是 JSON 字符串，同名不同形态；接给另一个数据源或下游输入前，先分清来源形态，再核对接收端属性类型、所需转换与引用方式（源资源条件化时覆盖条件为假的分支）。形态对照、逐项核实清单与转换未获证据时的取舍见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
- **连接配置可能含凭据。** `Config` 中的敏感内容不要明文写入模板正文、参数默认值或栈输出，处理方式见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。

## 信息不足时的查询入口

`Config` 内部键值、各类型 `Uri` 的地址格式、上游实例与工作空间的 ROS 资源类型，离线材料未展开：查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)，或按[核实 Datasource 字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)用 ROS `GetResourceType` 获取权威 schema。查询后仍无法确认的字段不要臆造，在交付中说明未确认项。

## 共享指引

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 原生模板通用写法（条件部署、常用函数、Outputs 规范）。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数定义与元数据规范。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品与专题目录。
