# ALB 字段查询与排查

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 查询顺序

1. 先读主入口的资源参考和对应专题（[实例与可用区规划](knowledge://clouds/aliyun/products/slb/alb-instance-zones.md)、[后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-backend-health.md)、[监听与内容路由](knowledge://clouds/aliyun/products/slb/alb-listener-rules.md)），确认类型、必填项和已知边界。
2. 专题未覆盖的属性、枚举或校验报错，用 `aliyun_api_doc` 取 ROS 资源元数据：`product="ros"`、`action="GetResourceType"`、`version="2019-09-10"`、`detail="full"`，按目标 `ResourceType`（如 `ALIYUN::ALB::ServerGroup`）核对完整 schema。
3. 元数据不可用时，用 `aliyun_doc_search`（`category_id=28850` 为 ROS 文档分类，`keywords` 用完整资源类型名加字段名）检索官方文档。
4. 仍不确定时读官方资源页：[ALB 资源目录](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)。本页与专题都是常用字段摘要，不替代目标版本的完整 schema。

## 瞬时故障怎么重试

- 元数据服务返回“暂时不可用”、文档检索出现域名解析失败等瞬时错误时，短暂等待后原样重试同一次调用一次。
- 重试仍失败就如实报告临时故障，并改用已核对的官方文档页继续；不要把瞬时失败当作该 API 或资源类型不受支持，也不要凭记忆补字段。
- 已经读过的同一份文档不重复读取；修复后只复核改动涉及的字段。

## 校验失败的排查顺序

1. 先对照专题里的易错边界：`AddressType` 大小写、监听默认动作里误写 `Weight`、`HealthCheckConfig` 字段名写成 NLB 写法、前后端协议不匹配、`Priority` / `Order` 重复。
2. 再核对枚举与数值范围：公开属性表、`GetResourceType` 回读和产品 API 文档可能给出不同范围或写法（例如 NLB 监听的 `IdleTimeout` 范围，见主入口的数值范围核对表）。以目标部署环境的 schema 为准，调用方明确指定取值时按其指定。
3. 只有摘录或部分取值时，按常见示例处理并查官方完整定义，不要把摘录当成完整枚举或校验白名单。

## 输出与引用核对

- `Ref` 返回资源 ID（实例、服务器组、监听、规则）；`DNSName` 必须用 `Fn::GetAtt` 从实例取，不能写常量。
- 数据源输出（如 `ZoneIds`、`Zones`）同样用 `Fn::GetAtt`，字段名以该数据源的定义为准。
- 模板生成阶段不宣称库存、配额、证书权限或可部署性已核验，这些要在真实部署前另行确认。

## 来源

- [ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)
- [ALIYUN::ALB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [ALIYUN::ALB::ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- [ALIYUN::ALB::Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- [ALIYUN::ALB::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
- [DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
