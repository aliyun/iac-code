# 选择 PAI-DSW 实例计费方式

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

为 DSW 交互式开发机确定计费方式时读本页，新建实例前做购买决策、复用已有实例时核对现状都适用。判别轴是**负载时长与稳定性**，不是默认沿用按量计费，也不是按规格、镜像或单机/分布式选择。这是购买层面的决策，不替代模块选型（见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)），也不改变创建必填输入或创建/只读语义（见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)）。

## 官方适用条件

依据[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)的计费说明：

| 计费方式 | 付费形式与适用场景 | 摘录列出的适用模块 |
| --- | --- | --- |
| 按量计费 | 先使用后付费，按实际用量计费；适用于短期或不确定的工作负载，如测试环境、突发性需求、初期阶段的项目 | DSW、DLC、EAS、Designer |
| 包年包月 | 预付费，预付一定时间（如一月、一年）的费用，价格比按量付费更低；适用于长期、稳定的工作负载 | DSW、DLC、EAS |

- 两种计费方式的适用模块均包含 DSW，本判别对 DSW 实例成立；表中其他模块的适用性照录官方计费说明，不据此推断其 ROS 配置，也不推断摘录未列出的组合（如包年包月行未列 Designer，需要为 Designer 预付时先核对官方计费说明）。
- **长期稳定运行的交互式开发机选包年包月更省**：负载时长与稳定性可预期时，官方说明其价格低于按量；一律沿用按量会放弃该价格条件。
- **短期测试、突发需求、初期项目或用量/存续时间不确定的负载选按量计费**：按实际用量后付费，避免为用不完的预付周期承担成本。
- 摘录对包年包月只给出「比按量付费更低的价格」这一定性结论，未给出单价、折扣幅度或计费周期价格表；「更省」只能写到定性层面，不写具体折扣、单价或省钱金额，需要报价时查官方计费说明与购买页。
- 包年包月需按预付周期复核：预付的是整个周期（如一月、一年）的费用，负载在周期内结束或只是临时验证时，实际用量可能用不满已预付的周期，此时优先按量。退订与退费规则官方摘录未给出，按[官方产品概述](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)的完整计费说明与 PAI 购买/续费入口核对，不推断「随时可退」或「一概不可退」。

## 按负载时长与稳定性判别

1. 负载会长期、稳定运行（如团队常驻的交互式开发机）：选包年包月，以预付时长换取更低价格。
2. 负载是短期测试、突发性需求或初期项目，时长与是否持续不确定：选按量计费，按实际用量付费。
3. 时长与稳定性尚无法判断时，先按「短期/不确定」处理选按量计费；负载转为长期稳定后再按本页判别评估包年包月。计费方式之间是否支持转换、如何转换及费用细节，摘录未给出，以官方计费文档与产品操作路径为准，本页不推断。

## 资源包边界

官方摘录的资源包行只确认「预付费购买特定资源的配额包」，适用场景与适用模块在「适用于大…」处截断。资源包是否适用 DSW、覆盖哪些资源与配额保持未知；需要评估时查[官方产品概述](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)完整计费表与购买入口，不把截断摘录扩写成「资源包适用于 DSW」或完整适用清单。

## 复用已有实例：只读核对现状

复用栈外已有 DSW 实例时，用 `DATASOURCE::PaiDswApi::Instance` 按 `InstanceId` 查询，经 `Fn::GetAtt` 读取 `PaymentType`（官方描述为「资源的支付类型」）核对当前计费方式，再对照上述适用条件判断是否匹配负载的时长与稳定性（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)）。查询输入、刷新策略与输出集合见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)，本页不重复。栈外刚改过计费方式时，缺省 `RefreshOptions: Never` 的数据源在本栈更新后仍返回上次查询时点的 `PaymentType`，据此下结论会误判「计费与负载不匹配」；先按该专题的刷新判别确认结果时点，再决定是否调整购买方式。

- `PaymentType` 的返回取值集合在官方摘录中未列出：核对现状时读取查询实际返回的值，再对照本页适用条件判断；不预设返回值字面量，也不把某个固定字符串当作包年包月或按量的判据写进模板的条件、输出或校验。取值含义以[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)与 PAI 计费文档为准。
- 数据源只读，不创建、修改实例或改变计费方式；核对现状不等于变更。
- 计费方式与负载形态不匹配时，调整属购买/续费或实例管理操作，查[PAI 官方文档](https://help.aliyun.com/zh/pai/)对应说明；现有资料未给出转换路径时保持未知，不在模板中推断。
- `SaveImage` 只决定保存环境后是否关闭实例，不是计费开关，也不能据它推断计费或停机时长（见创建专题）。

## 创建侧落地边界

「长期稳定负载选包年包月」是产品层决策，不等于 ROS 创建资源一定存在可直接填写的计费字段。现有官方摘录未列出 `ALIYUN::PaiDswApi::Instance` 的创建侧计费输入项；`PaymentType` 在创建资源与数据源中都是输出属性，不是输入属性，不写入任何一方的 `Properties`（边界见查询专题）。

创建侧承载计费方式的字段名、层级、取值、是否支持包年包月及预付周期表达，以[ALIYUN::PaiDswApi::Instance 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)或 `GetResourceType` 为准；未覆盖时按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)的顺序核对。未核实前不杜撰 `PaymentType`、`ChargeType`、`Period` 等输入字段或取值，也不把 API/SDK 付费参数直接当作 ROS 属性。计费判别不改变必填输入集合（`EcsSpec`、`ImageUrl`、`InstanceName`）；模板只写调用方要求且官方 schema 支持的字段，不因成本判别主动新增未被要求的计费或周期属性。包年包月实例若经栈外渠道购买并持有，本栈只读复用时走数据源传入 `InstanceId`，不接管其生命周期。

## 容易踩的坑

- 长期稳定开发机一律按量计费：漏读适用条件，放弃包年包月的更低价格。
- 为短期测试或突发需求预付包年包月：负载不确定，预付费用可能用不完。
- 把资源包截断摘录扩写成「资源包适用于 DSW」：适用模块未核实。
- 把 `PaymentType` 输出当作可写输入，或据只读查询声称已更改付费方式。
- 预设 `PaymentType` 的返回字面量并据此写条件或输出：官方摘录未给出该返回值的取值集合。
- 把「价格更低」扩写成具体折扣、单价或省钱金额：摘录只有定性结论，没有数值。
- 把「DSW 适用两种计费」误读为「ROS 创建模板已支持计费字段」：产品计费适用性不等于创建侧字段已核实。
- 把 `SaveImage`、实例关闭或停机与计费方式混为一谈。
