# 阿里云 Elasticsearch 产品指南

阿里云 Elasticsearch（检索分析服务 Elasticsearch 版）是基于开源 Elasticsearch 构建的全托管检索与分析服务，支持实时检索、分析与可视化。官方产品资料说明其提供 Elasticsearch、Logstash、Kibana、Beats 等 Elastic Stack 组件，并集成 X-Pack 的安全、SQL、机器学习、告警、监控等能力；常见用途包括实时日志分析处理、信息检索、多维查询和统计分析。产品能力总览见 [阿里云 Elasticsearch 产品文档](https://help.aliyun.com/zh/es/) 与 [什么是阿里云Elasticsearch](https://help.aliyun.com/zh/es/product-overview/what-is-alibaba-cloud-elasticsearch)。

本入口用于 ROS 模板的产品选型、资源关系和字段决策，覆盖 `ALIYUN::ElasticSearch::Instance` 与 `ALIYUN::ElasticSearchServerless::App`。完整属性、枚举、嵌套路径与返回值以目标环境官方资源 schema 为准；本页不表示库存、权限、部署或运行时状态已验证。

## 核心选型

| 形态 | 何时采用 | 创建基线 |
| --- | --- | --- |
| `ALIYUN::ElasticSearch::Instance` | 需要自选 Elasticsearch 版本、数据节点规格与数量，或需要专有主节点、Kibana 节点、VPC 交换机、公网/私网与 Kibana 访问控制。 | `DataNode`、`Password`、`VSwitchId`、`Version` 必填。 |
| `ALIYUN::ElasticSearchServerless::App` | 需要以应用为交付单元，用初始认证和配额承载检索或日志负载，而不自行规划集群节点。 | `AppName`、`Authentication`、`QuotaInfo` 必填。 |

- 用户已明确指定 ROS 资源类型时，不要因产品偏好替换类型；两类资源的属性集合、嵌套路径和 `Fn::GetAtt` 返回值集合不同，不能互相平移。
- 集群实例的网络、节点、计费、访问与更新判断见 [创建并运维 Elasticsearch 集群实例](knowledge://clouds/aliyun/products/elasticsearch/cluster-instance.md)。
- Serverless 应用的认证、配额、公网/私网访问与更新判断见 [创建 Elasticsearch Serverless 应用](knowledge://clouds/aliyun/products/elasticsearch/serverless-app.md)。
- 嵌套结构、枚举或来源冲突影响结论时，先按 [Elasticsearch ROS 字段核实与冲突处理](knowledge://clouds/aliyun/products/elasticsearch/schema-lookup-and-conflicts.md) 核对目标 schema；摘录中的取值只作常见示例，不作为完整白名单。
- 密码与初始认证由调用方提供，不在产品页固化真实值；复杂对象可由调用方提供并整体传入，敏感参数按用户要求设置 `NoEcho: true`。

## 官方来源

- 产品总览：<https://help.aliyun.com/zh/es/>
- 什么是阿里云Elasticsearch：<https://help.aliyun.com/zh/es/product-overview/what-is-alibaba-cloud-elasticsearch>
- `ALIYUN::ElasticSearch::Instance` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb>
- `ALIYUN::ElasticSearchServerless::App` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app>
