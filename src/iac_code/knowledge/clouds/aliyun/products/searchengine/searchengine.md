# 开放搜索向量检索版/召回引擎版（SearchEngine）

阿里云 OpenSearch 托管在线检索服务：向量检索版支持倒排与向量混合搜索，适合图搜、音视频搜索、推荐、问答；召回引擎版面向大规模文本召回，支持 SQL 查询、实时更新与索引压缩降本，适合耗时、时效与成本敏感的业务（[产品简介](https://help.aliyun.com/zh/open-search/what-is-opensearch-1/)、[召回引擎版](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）。实例部署在 VPC 内，应用经连接地址 `Endpoint` 访问。字段缺项、截断或冲突时按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)核对；未核实项不写成约束。

## 资源选型与创建要点

- 新建并由栈管理实例：`ALIYUN::SearchEngine::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)）。必填 `Properties` 十项（已核实）：`ChargeType`、`Password`、`QrsNum`、`QrsSpec`、`SearcherDocSize`、`SearcherNum`、`SearcherSpec`、`UserName`、`VpcId`、`VSwitchId`；其他部署模式的条件必选项查官方定义。`QrsNum`、`SearcherNum`、`SearcherDocSize` 为整数（参数 `Type: Number`），其余 String。交换机须属于 `VpcId` 指定的 VPC，实例资源不建网。输出经 `Fn::GetAtt` 取 `InstanceId`、`Endpoint`，不用 `Ref` 资源自身。网络依赖、账号口令、条件化交付与计费取值见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 只读查询已有实例、不接管生命周期：`DATASOURCE::SearchEngine::Instances`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)）。无必填属性；可选输入仅 `InstanceId`、`ResourceGroupId`、`RefreshOptions`；`InstanceId` 是输入不是输出，只读返回 `InstanceIds`、`Instances`，不含 `Endpoint`，也不能变配。返回属性经 `Fn::GetAtt` 读取而非 `Ref` 自身。绑定与输出见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)；接入前的基数与身份核对见[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。
- 「向量检索版/召回引擎版」是产品版本描述，已核实的创建属性中没有版本选择字段；落实版本或规格前按官方定义或 ROS `GetResourceType` 核对，勿发明字段。

## 是否声明数据源

| 场景 | 结论 |
| --- | --- |
| 同栈新建后引用 | 不声明数据源，直接 `Fn::GetAtt` 本栈实例输出。 |
| 跨栈复用或盘点已有实例 | 声明数据源，按 `InstanceId` 或 `ResourceGroupId` 查询；接入单个目标前先按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)唯一定位，再按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)核对，查到不等于适合复用；纯盘点只输出列表时不要求唯一。 |
| 输出必须跟随最新实例状态 | 仅此时把 `RefreshOptions` 从默认 `Never` 改为 `Always`；输出未变排查见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。 |

## 关键约束与生效条件

- 计费简判：新建 `ChargeType` 按官方取值核对，属性表列 `Postpay`（后付费/按量付费）；完整 schema 取值与参数层限制见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」。既有实例改计费或创建属性不承诺原地生效，先按[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)核实替换/删除后果，再选迁移或保持模板不动。
- 容量定稿：容量已给定直接绑定回读，自定数值才读[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)。
- 目标身份简判：空列表停止接入；单项须详情 `InstanceId` 与调用方目标实例 ID 全等才放行；多项须按目标 ID 全等恰好命中一项才放行，命中零项或多于一项都停止。停止时回读查询输入与传入值，输入确有修正后重新核对，仍不唯一即停止并交回确认；不默认取首项，不凭 `Description`/`UserName` 猜测，不把 `RefreshOptions` 当消歧。过滤组合、排序与空结果语义官方未说明，不得臆断。放行后才进入复用适用性判断，分支与证据见[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)。
