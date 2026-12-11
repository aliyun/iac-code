# 开放搜索向量检索版/召回引擎版（SearchEngine）

开放搜索向量检索版/召回引擎版属于阿里云智能开放搜索 OpenSearch 产品族，用于构建托管的在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频搜索、推荐、问答等场景；召回引擎版面向大规模分布式文本召回，支持 SQL 查询与秒级生效的数据实时更新，内置索引压缩策略降低成本，适合对查询耗时敏感、时效性要求高且关注成本的业务（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。服务以实例为单位交付：在线系统由查询节点（Qrs）与数据节点（Searcher）组成，实例部署在专有网络（VPC）内，应用通过实例连接地址（Endpoint）访问。

ROS 中对应两类资源：

- `ALIYUN::SearchEngine::Instance`：创建并管理一个搜索引擎实例（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。
- `DATASOURCE::SearchEngine::Instances`：只读查询已存在的实例，不创建实例（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。

## 核心选型：新建还是复用

- **新建实例**：业务需要一套新的检索服务时声明 `ALIYUN::SearchEngine::Instance`，网络依赖、账号口令、节点与存储的创建期规划见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- **复用已有实例**：目标实例已存在（跨栈复用、按实例 ID 或资源组盘点）时声明 `DATASOURCE::SearchEngine::Instances`，把查询结果供其他资源或输出项引用，过滤、刷新策略与条件化查询见[查询与复用已有实例](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
- 两类资源相互独立，数据源不是创建实例的前置依赖：同栈新建实例后直接 `Fn::GetAtt` 引用其 `InstanceId`/`Endpoint` 即可，无需再挂数据源；新建实例的输出 `InstanceId` 也可作为数据源的过滤输入。
- **版本与场景**：向量/多模态混合检索选向量检索版；大规模文本召回、SQL 查询与索引压缩降本选召回引擎版。「向量检索版/召回引擎版」是产品版本描述，已核实的资源 schema 中没有版本选择属性；需要落实具体版本或规格时先核对官方资源定义中的对应属性，不要凭产品名发明属性。

## 会改变设计的关键约束

以下判断仅适用于上述两类 ROS 资源，不据此增删模板中的其他资源，也不推广为产品全局限制；具体取值与操作细节见对应专题：

- 计费没有预付选项：`ChargeType` 的允许取值全部是后付费别名，凭其他产品经验写入预付费值会校验失败，见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 网络必须事先存在：`VpcId`、`VSwitchId` 必填且交换机须属于该 VPC，实例资源不负责建网；复用已有网络还是同栈新建的选择见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 实例全部属性不允许更新：节点数量、规格、存储与网络是创建期决策，变更按资源替换处理，容量规划须在创建前定稿，见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 实例口令规则比常见 ECS 等产品更严，不能套用其他产品的密码复杂度经验，见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 输入与输出名称易混：实例输出是 `Endpoint`、`InstanceId`；数据源输出是 `InstanceIds`、`Instances`，而 `InstanceId` 在数据源上是输入过滤条件，见[查询与复用已有实例](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。

## 约束缺失时的查询入口

专题未覆盖的字段、规格枚举（`QrsSpec`/`SearcherSpec`）、存储单位与范围（`SearcherDocSize`）、刷新策略语义与默认值（`RefreshOptions`）或条件必填项，用 ROS `GetResourceType`（指定目标资源类型）或上方两篇官方资源文档核实后再写入；无法确认时明确说明待确认项，不凭印象或其他产品经验补值。产品能力、版本差异与控制台操作查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)。规格可售性、库存、权限与部署健康需另行确认。
