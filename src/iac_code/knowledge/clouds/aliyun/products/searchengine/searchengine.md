# 开放搜索向量检索版/召回引擎版（SearchEngine）

开放搜索向量检索版/召回引擎版是阿里云 OpenSearch 的托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频搜索、推荐、问答等场景；召回引擎版面向大规模文本召回，支持 SQL 查询、实时更新与索引压缩降本，适合对耗时、时效和成本敏感的业务（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。服务以实例为单位交付，实例部署在 VPC 内，应用通过连接地址 `Endpoint` 访问。

## 资源选型与何时声明查询数据源

新建并管理实例用 `ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）；只读查询已有实例、不接管其生命周期用 `DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。版本选择：向量/多模态混合检索选向量检索版；大规模文本召回、SQL 查询与索引压缩降本选召回引擎版；「向量检索版/召回引擎版」是产品版本描述，已核实 schema 无版本选择属性，落实版本或规格前先核对官方资源定义，不要发明字段。

是否声明数据源只按三分支判断：

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源（数据源不是创建实例的前置依赖），直接 `Fn::GetAtt` 本栈实例的 `InstanceId` 或 `Endpoint`；创建见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，查询侧/数据侧容量字段归位、取值查证与创建前定稿见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)，变更与既有实例保护见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。 |
| 跨栈复用或盘点已有实例 | 声明数据源，按 `InstanceId` 或 `ResourceGroupId` 查询；查到不等于适合复用，先按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对再接入，查询与输出细节见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。 |
| 输出必须跟随最新实例状态 | 仅此时把 `RefreshOptions` 从默认 `Never` 改为 `Always`；输出未变排查见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。 |

数据源无必填属性，可选输入仅 `InstanceId`、`ResourceGroupId`、`RefreshOptions`；只读返回 `InstanceIds`（实例 ID 列表）与 `Instances`（实例详情列表）。`InstanceId` 是输入属性、不是输出，输出经 `Fn::GetAtt` 读取返回属性：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "InstanceIds"] }
```

## 会改变设计的关键约束

- 计费仅后付费：[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)属性表写作 `Postpay`，示例创建输入使用 `POSTPAY`；ROS `GetResourceType` 的 `AllowedValues` 给出八个后付费写法。调用方要求覆盖官方完整枚举时，取 schema 列表并按要求的顺序排列，不能把单值示例当全集；细则见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，双实例并行成本见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
- 输入参数元数据：省略 `Default` 已触发缺值报错；调用方仅说「必填」不自动加 `Required`，只有点名该元数据才写，见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 网络必须事先存在：`VpcId`、`VSwitchId` 必填且交换机须属于该 VPC，实例资源不负责建网；见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 资料核对顺序：创建/管理实例与只读查询分别核对对应 ROS 官方资源文档；摘录截断、约束写作「无」或需要完整枚举时，用 `GetResourceType` 按准确类型复核，再到 OpenSearch 产品文档补业务语义；一次失败或截断不证明全库缺失，未核实项不要写成约束，见[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)。
- 创建前容量定稿：查询侧与数据侧容量字段职责不同且不允许更新；先完成字段归位、取值核实与提交前确认，未确认前不要创建，未核实的规格、单位、范围或换算不得编造成推荐值，见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 实例十项属性全部必填且不允许更新：改模板属性不能原地生效，也不会默认自动替换；见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
